from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, joinedload, selectinload

from core.logging_config import get_logger
from core.exceptions import DoctorNotFound, PatientNotFound, AppointmentNotFound
from models.appointments import Appointment
from models.doctors import Availability, Doctor
from models.patients import Patient
from models.payments import Payment
from schemas.appointments import AppointmentStatus, CreateAppointment
from schemas.payments import PaymentStatus
from services.common import exit_data
from services.payment_service import get_appointment_payment_receipt

logger = get_logger(__name__)

SLOT_GAP = 15
HOSPITAL_TZ = ZoneInfo("Asia/Kolkata")

def get_all_slots(start_time: time, end_time: time) -> list:
    slots = []
    current_minutes = start_time.hour * 60 + start_time.minute
    end_time_minutes = end_time.hour * 60 + end_time.minute

    while current_minutes <= end_time_minutes:
        
        hr = current_minutes // 60
        minute = current_minutes  % 60
        slots.append(f"{hr:02d}:{minute:02d}")
        current_minutes = current_minutes + SLOT_GAP

    return slots

def get_bookslots_of_doctor(db: Session, doctor_id: int, ap_date: date):
    try:
        booked_slots = set()
        stmt = select(Appointment).where(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == ap_date,
            Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRM])
        )
        booked_appointments = db.scalars(stmt).all()

        if booked_appointments:
            for ap_time in booked_appointments:
                formatted_time = ap_time.appointment_time.strftime("%H:%M")
                booked_slots.add(formatted_time)

        return booked_slots
    
    except SQLAlchemyError:
        raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Database error occurred while fetching booked slots."
        )



def get_available_time_slots(db: Session, doctor_id: int, ap_date: date):
    try:
        doctor = db.get(Doctor, doctor_id)

        if doctor is None:
            raise DoctorNotFound()
        
        get_day = ap_date.strftime('%A')
        stmt = select(Availability).where(
            Availability.doctor_id == doctor_id,
            Availability.day == get_day
            )
        
        doctor_times = db.scalars(stmt).first()

        if doctor_times is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Doctor not available on this date"
            )
        
        available_slots = []
        all_slots = get_all_slots(doctor_times.start_time, doctor_times.end_time)
        booked_slots = get_bookslots_of_doctor(db, doctor_id, ap_date)

        if not booked_slots or len(booked_slots) == 0:
            available_slots = all_slots

            return available_slots
        else:
            for slot in all_slots:
                if slot not in booked_slots:
                    available_slots.append(slot)

        if not available_slots:

            raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="No slots available for this date. Please check another date."
       )
        return available_slots

    except SQLAlchemyError:
        logger.exception("db_error_fetching_time_slots",
                         doctor_id=doctor_id,
                         ap_date=str(ap_date))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while fetching time slots."
        )
       
def create_appointment_in_db(db: Session,
                             payload: CreateAppointment,
                             userid: int):
    patient_id = payload.patient_id
    doctor_id = payload.doctor_id
    ap_date = payload.appointment_date
    ap_time = payload.appointment_time

    try:
        doctor = db.scalars(select(Doctor).where(
             Doctor.id == doctor_id,
             Doctor.is_active == True)).first()

        if doctor is None:
            raise DoctorNotFound()
        
        patient = db.get(Patient, patient_id)
        if patient is None:
                    raise PatientNotFound()
        
        appointment_dt = datetime.combine(ap_date, ap_time, tzinfo=HOSPITAL_TZ)
        if appointment_dt <= datetime.now(HOSPITAL_TZ):
             raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Please select a future date and time"
        )

        get_day = ap_date.strftime('%A')
        stmt = select(Availability).where(
                    Availability.doctor_id == doctor_id,
                    Availability.day == get_day
                    )
        doctor_times = db.scalars(stmt).first()
        if doctor_times is None:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Doctor not available on this date"
                    )
        is_already_book = db.scalars(select(Appointment).where(
                    Appointment.doctor_id == doctor_id,
                    Appointment.appointment_date == ap_date,
                    Appointment.appointment_time == ap_time,
                    Appointment.status.in_([
                        AppointmentStatus.CONFIRM,
                        AppointmentStatus.PENDING
                    ])
                )).first()
        
        if is_already_book is not None:
                    logger.warning("already_booked_slot", doctor_id=doctor_id, ap_date=ap_date, ap_time=ap_time)
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Appointment already booked on this time slot"
                    )
        formatted_ap_time = ap_time.strftime("%H:%M")
        # valid_slots = get_all_slots(doctor_times.start_time, doctor_times.end_time)
        valid_slots = get_available_time_slots(db, doctor_id=doctor_id, ap_date=ap_date)
        if formatted_ap_time not in valid_slots:
            logger.warning("inalide_time_slot", doctor_id=doctor_id, ap_date=ap_date, ap_time=ap_time)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid time slot. Please choose a valid slot from the schedule."
            )

        
        
        appointment = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            fees= doctor.fees,
            appointment_date=ap_date,
            appointment_time=ap_time,
            created_by=userid
            )
        db.add(appointment)
        db.commit()
        db.refresh(appointment)
        logger.info("appointment_booked_successfully", doctor_id=doctor_id, ap_date=ap_date, ap_time=ap_time)
        return appointment
    except IntegrityError:
         db.rollback()
         logger.exception("duplicate_conflict_on_appointment", doctor_id=doctor_id, ap_date=ap_date, ap_time=ap_time)
         raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Appointment already booked on this time slot (Duplicate Conflict)"
        )
    except SQLAlchemyError:
         db.rollback()
         logger.exception("appointment_booking_failed", doctor_id=doctor_id, ap_date=ap_date, ap_time=ap_time)
         raise HTTPException(
                     status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                     detail="Database error occurred while creating appointment."
                 )

def change_appointment_status_in_db(db: Session, appointment_id: int, payload):
    ap_status = payload.status
    appointment = db.get(Appointment, appointment_id)

    if appointment is None:
         raise AppointmentNotFound()
    
    if appointment.status == ap_status:
         return appointment
    
    if appointment.status in {AppointmentStatus.CANCEL}:
         raise HTTPException(
              status_code=status.HTTP_400_BAD_REQUEST,
              detail="Cannot change status of an appointment"
         )
    
    if ap_status == AppointmentStatus.CONFIRM:
             payment = db.scalars(select(Payment).where(
                  Payment.appointment_id == appointment_id,
                  Payment.status == PaymentStatus.SUCCESS)).first()
    
             if payment is None:
                  raise HTTPException(
                       status_code=status.HTTP_402_PAYMENT_REQUIRED,
                       detail="Payment not completed. Cannot confirm appointment."
                  )
         
    try:
         appointment.status = ap_status
         db.commit()
         db.refresh(appointment)
         return appointment
    
    except SQLAlchemyError:
         db.rollback()
         raise HTTPException(
                              status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                              detail="Database error occurred while updating appointment status."
                          )

def get_all_appointment_from_db(db: Session, pagination, status):
    try:
        stmt = select(Appointment).options(
             selectinload(Appointment.patient).load_only(
                  Patient.first_name,
                  Patient.last_name,
                  Patient.patient_code,
                  Patient.age,
                  Patient.phone,
                  Patient.gender
             ),
             selectinload(Appointment.doctor).load_only(
                  Doctor.first_name,
                  Doctor.last_name
             )
             )

        if status is not None:
             stmt = stmt.where(Appointment.status == status)

        stmt = stmt.order_by(Appointment.created_at.desc()).limit(pagination.limit).offset(pagination.skip)
        
        appointments = db.scalars(stmt).all()

        # logger.info(
        #     "appointments_fetched",
        #     total=len(appointments)
        # )

        return appointments

    except SQLAlchemyError:
        # logger.exception("appointments_fetch_failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch appointments"
        )


def get_single_appointment_from_db(
    db: Session,
    ap_id: int
):
    try:
        stmt = (
            select(Appointment)
            .options(
                selectinload(Appointment.patient),
                selectinload(Appointment.doctor)
            )
            .where(Appointment.id == ap_id)
        )

        appointment = db.scalars(stmt).first()

    except SQLAlchemyError:
        # logger.exception(
        #     "appointment_fetch_failed",
        #     appointment_id=ap_id
        # )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch appointment"
        )

    if appointment is None:
        # logger.warning(
        #     "appointment_not_found",
        #     appointment_id=ap_id
        # )

        raise AppointmentNotFound()

    # logger.info(
    #     "appointment_fetched",
    #     appointment_id=ap_id
    # )

    return appointment
          
def get_patient_appointments_from_db(
    db: Session,
    patient_id: int
):
    stmt = (
        select(Appointment)
        .where(Appointment.patient_id == patient_id)
        .order_by(Appointment.appointment_date.desc())
    )

    return db.scalars(stmt).all()

def get_appointment_receipt_from_db(db: Session, appointment_id: int):
    try:

        appointment = exit_data(db, Appointment, appointment_id)

        payment = db.scalars(select(Payment).where(
             Payment.appointment_id == appointment.id,
             Payment.status == PaymentStatus.SUCCESS
        )).first()

        if payment is None:
             raise HTTPException(
                  status_code=status.HTTP_404_NOT_FOUND,
                  detail="Success payment not found"
             )

        response = get_appointment_payment_receipt(db, payment_id=payment.id)
        response["appointment"] = f"{appointment.appointment_date} {appointment.appointment_time}"
        response["patient"] = f"{appointment.patient.first_name} {appointment.patient.last_name}"
        response["doctor"] = f"{appointment.doctor.first_name} {appointment.doctor.last_name}"

        return response

    except SQLAlchemyError:
        # logger.exception("appointments_fetch_failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch appointments"
        )

def get_doctor_appointments(db: Session, doctor_id: int, from_date: date, to_date: date | None):
    try:

        exit_data(db, Doctor, doctor_id)

        if to_date is not None and from_date > to_date:
             raise HTTPException(
                  status_code=status.HTTP_400_BAD_REQUEST,
                  detail="From date must be less than or equal to to date"
             )

        stmt = select(Appointment).options(
             joinedload(Appointment.patient)
             ).where(Appointment.doctor_id == doctor_id)

        if to_date is not None:
             stmt = stmt.where(Appointment.appointment_date.between(from_date, to_date))
        else:
             stmt = stmt.where(Appointment.appointment_date == from_date)

        stmt = stmt.order_by(Appointment.appointment_date, Appointment.appointment_time)

        appointments = db.scalars(stmt).all()


        return appointments

    except SQLAlchemyError:
        # logger.exception("appointments_fetch_failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch appointments"
        )