from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload, selectinload

from models.admissions import Admission
from models.appointments import Appointment
from models.bill_items import BillItem
from models.bills import Bill
from models.doctors import Doctor
from models.patients import Patient
from models.wards import Wards
from core.exceptions import WardNotFound, AdmissionNotFound
from schemas.admissions import AdmissionStatus
from schemas.bills import BillStatus
from services.common import exit_data
from utils.generate import generate_bill_number


def patient_already_admitted(db: Session, patient_id: int):
    try:
        stmt = select(Admission).where(
            Admission.patient_id == patient_id,
            Admission.status == AdmissionStatus.ADMITTED.value)
        admission = db.scalars(stmt).first()

        if admission is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Patient already admitted"
            )
        
        return admission
    
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error accourd while fetching data"
        )


def create_admission_in_db(db: Session, payload):
    try:
        apt_id = payload.appointment_id
        patient_id = payload.patient_id
        doctor_id = payload.doctor_id
        ward_id = payload.ward_id
        
        patient = exit_data(db, Patient, patient_id)

        patient_already_admitted(db, patient_id=patient.id)

        doctor = exit_data(db, Doctor, doctor_id)

        if not doctor.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Doctor is inactive"
            )

        if apt_id is not None:
            appointment = exit_data(db, Appointment, apt_id)

            if appointment.patient_id != patient_id or appointment.doctor_id != doctor_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Appointment does not match patient or doctor"
                )

        stmt = select(Wards).where(Wards.id == ward_id).with_for_update()
        ward = db.scalars(stmt).first()

        if ward is None:
            raise WardNotFound()

        if not ward.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ward is inactive"
            )

        if ward.available_beds is None or ward.available_beds <=0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No beds available in this ward"
            )

        admission = Admission(**payload.model_dump())

        db.add(admission)
        ward.available_beds -= 1
        db.flush()

        bill = Bill(
            admission_id=admission.id,
            bill_number=f"BILL-{admission.id}",
            sub_total=Decimal("0.00"),
            total_amount=Decimal("0.00"),
            paid_amount=Decimal("0.00"),
            remaining_amount=Decimal("0.00")

        )

        db.add(bill)
        db.flush()
        bill.bill_number = generate_bill_number(bill.id)
        
        biil_item = BillItem(
            bill_id=bill.id,
            ward_id=ward_id,
            qunatity=1,
            unit_price=ward.daily_charge
        )
        db.add(biil_item)

        initial_charge = biil_item.qunatity * biil_item.unit_price
        bill.sub_total = initial_charge
        bill.total_amount = initial_charge
        bill.remaining_amount = initial_charge

        db.commit()
        db.refresh(admission)

        return admission

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while creating admission."
        )

    except Exception:
        db.rollback()
        raise

def get_admission_by_id(db: Session, admission_id: int):
    try:
        
        stmt = select(Admission).options(
                    joinedload(Admission.patient),
                    joinedload(Admission.doctor).load_only(
                        Doctor.first_name,
                        Doctor.last_name
                    ),
                    joinedload(Admission.ward).load_only(
                        Wards.ward_name,
                        Wards.ward_type
                    ),
                    selectinload(Admission.bills)
                    ).where(Admission.id == admission_id)
        admission = db.scalars(stmt).first()
        return admission

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while creating admission."
        )

    except Exception:
        db.rollback()
        raise

def get_all_admission_from_db(db: Session, pagination, status):
    try:
        stmt = select(Admission).options(
            joinedload(Admission.patient).load_only(
                Patient.first_name,
                Patient.last_name,
                Patient.patient_code,
                Patient.phone,
                Patient.gender
            ),
            joinedload(Admission.doctor).load_only(
                Doctor.first_name,
                Doctor.last_name
            ),
            joinedload(Admission.ward).load_only(
                Wards.ward_name,
                Wards.ward_type
            ),
            selectinload(Admission.bills).load_only(
                Bill.status,
                Bill.remaining_amount
            )
            
        )
        #print(status)
        if status is not None:
            stmt = stmt.where(Admission.status == status)

        stmt = stmt.order_by(Admission.admission_date.desc()).limit(pagination.limit).offset(pagination.skip)

        admissions = db.scalars(stmt).all()   
        return admissions

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while creating admission."
        )

    except Exception:
        db.rollback()
        raise

def change_admission_status(db: Session, admission_id: int):
    try:
        admission = db.scalar(select(Admission).where(
            Admission.id == admission_id
            ).with_for_update())
        
        if admission is None:
            raise AdmissionNotFound()

        if admission.status == AdmissionStatus.DISCHARGED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Patient already discharged"
            )

        if admission.status != AdmissionStatus.ADMITTED:
             raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Admission cannot be discharged from current status"
            )

        bill = db.scalars(select(Bill).where(Bill.admission_id == admission_id)).first()

        if bill is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No bill found for this patient"
            )

        if bill.status != BillStatus.PAID:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Patient cannot be discharged until the bill is fully paid"
            )
        
        if admission.status == AdmissionStatus.ADMITTED:
            admission.status = AdmissionStatus.DISCHARGED
            admission.discharge_date = datetime.now(timezone.utc)

            ward = exit_data(db, Wards, admission.ward_id)

            if ward.available_beds >= ward.total_beds:
                raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ward capacity is already fully available"
                )
            
            ward.available_beds += 1

        db.commit()
        db.refresh(admission) 

        return admission

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while creating admission."
        )

    except Exception:
        db.rollback()
        raise

def get_patient_admission_from_db(db: Session, patient_id: int):
    try:
        patient = exit_data(db, Patient, patient_id)

        return patient.admissions

    except SQLAlchemyError:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while creating admission."
        )

    except Exception:
        raise
    