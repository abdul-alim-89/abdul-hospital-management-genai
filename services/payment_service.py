import hashlib
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from models.appointments import Appointment
from models.bills import Bill
from models.payments import Payment
from core.exceptions import AppointmentNotFound
from schemas.appointments import AppointmentStatus
from schemas.bills import BillStatus
from schemas.payments import PaymentMethod, PaymentStatus
from services.common import exit_data
from tasks.emails import appointment_booking_confirmation


def get_by_idempotency_key(db: Session, key, bill_id:int | None = None, ap_id:int | None = None):

    stmt = select(Payment).where(Payment.idempotency_key == key)

    if bill_id is not None:
        stmt = stmt.where(Payment.bill_id == bill_id)

    if ap_id is not None:
        stmt = stmt.where(Payment.appointment_id == ap_id)
    
    data = db.scalars(stmt).first()

    return data

def fun_request_hash(payload):
    return hashlib.sha256(payload.model_dump_json().encode()).hexdigest()

def process_appointment_payment(db: Session,
                                idempotency_key,
                                appointment_id: int,
                                payload):
    
    request_hash = fun_request_hash(payload)
    
    already_present = get_by_idempotency_key(db, key=idempotency_key, ap_id=appointment_id)
    
    if already_present is not None:
        if already_present.request_hash != request_hash:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                        detail="Idempotency-Key was used with a different request"
                    )
        return already_present, True

    appointment = db.get(Appointment, appointment_id)

    if appointment is None:
         raise AppointmentNotFound()
    
    if appointment.status != AppointmentStatus.PENDING:
         raise HTTPException(
              status_code=status.HTTP_400_BAD_REQUEST,
              detail="Appointment is not pending"
         )

    if payload.amount != appointment.fees:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid payment amount"
        )
    
    payment_status = PaymentStatus.PENDING
    payment_method = payload.method

    if payment_method == PaymentMethod.CASH or payment_method == PaymentMethod.UPI:
        payment_status = PaymentStatus.SUCCESS
    
    payment = Payment(
        amount=appointment.fees,
        method=payment_method,
        status=payment_status,
        note=payload.note,
        appointment_id=appointment_id,
        idempotency_key=idempotency_key,
        request_hash=request_hash
                      )
    try:
        db.add(payment)
        if payment.status == PaymentStatus.SUCCESS:
             appointment.status = AppointmentStatus.CONFIRM

        elif payment.status == PaymentStatus.FAILED:
             appointment.status = AppointmentStatus.CANCEL

        elif payment.status == PaymentStatus.PENDING:
             appointment.status = AppointmentStatus.PENDING

        db.commit()
        db.refresh(payment)

        if payment.status == PaymentStatus.SUCCESS:
            appointment_booking_confirmation.delay(appointment_id)
        
        return payment, False
    
    except SQLAlchemyError:
         db.rollback()
         raise HTTPException(
                     status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                     detail="Database error occurred while creating payment."
                 )

def get_appointment_receipt_from_db(
    db: Session,
    apt_id: int
):
    try:
        stmt = (
            select(Appointment)
            .options(
                joinedload(Appointment.patient),
                joinedload(Appointment.doctor)
            )
            .where(Appointment.id == apt_id)
        )

        appointment = db.scalars(stmt).first()

        if appointment is None:
            raise AppointmentNotFound()

        payment_stmt = (
            select(Payment)
            .where(
                Payment.appointment_id == apt_id,
                Payment.status == PaymentStatus.SUCCESS
            )
            .order_by(Payment.id.desc())
        )

        payment = db.scalars(payment_stmt).first()

        if payment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Successful payment not found"
            )

        return {
            "receipt_no": f"APT-{payment.id:06d}",
            "appointment_id": appointment.id,
            "patient_name": (
                f"{appointment.patient.first_name} "
                f"{appointment.patient.last_name}"
            ),
            "doctor_name": (
                f"{appointment.doctor.first_name} "
                f"{appointment.doctor.last_name}"
            ),
            "appointment_date": appointment.appointment_date,
            "appointment_time": appointment.appointment_time,
            "amount_paid": payment.amount,
            "payment_method": payment.method.value,
            "payment_status": payment.status.value,
            "payment_date": payment.created_at,
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch appointment receipt"
        )        



def create_payment_in_db(db: Session,
                         idempotency_key,
                         bill_id: int, 
                         payload):
    try:
        
        request_hash = fun_request_hash(payload)

        already_present = get_by_idempotency_key(db, key=idempotency_key, bill_id=bill_id)

        if already_present is not None:

            if already_present.request_hash != request_hash:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Idempotency-Key was used with a different request"
                )
            db.rollback()
            return already_present, True

        stmt = select(Bill).where(Bill.id == bill_id).with_for_update()

        bill = db.scalars(stmt).first()

        if bill.status == BillStatus.PAID:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bill already paid"
            )

        if bill.status == BillStatus.VOID:
            raise HTTPException(
                status_code=409,
                detail="Cannot pay a void bill"
            )

        amount = payload.amount
        method = payload.method
        payment_status = PaymentStatus.PENDING

        if amount <= Decimal("0.00"):
            raise HTTPException(
                        status_code=400,
                        detail="Payment amount must be greater than zero"
                    )

        if method == PaymentMethod.CASH or method == PaymentMethod.UPI:
            payment_status = PaymentStatus.SUCCESS

        note = payload.note
        
        if bill.status in (BillStatus.PARTIALLY_PAID, BillStatus.FINALIZED):
            
            if bill.remaining_amount <= 0:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Bill has no outstanding balance"
                )

            if amount > bill.remaining_amount:
                raise HTTPException(
                         status_code=status.HTTP_400_BAD_REQUEST,
                         detail="Payment exceeds outstanding balance"
                )

        payment = Payment(
            bill_id=bill_id,
            amount=amount,
            method=method,
            status=payment_status,
            note=note,
            idempotency_key=idempotency_key,
            request_hash=request_hash
            )
        db.add(payment)

        if payment.status == PaymentStatus.SUCCESS:
            bill.paid_amount += amount
            bill.remaining_amount = bill.total_amount - bill.paid_amount
            
            if bill.status == BillStatus.DRAFT:
                pass

            elif bill.remaining_amount == Decimal("0.00"):
                bill.status = BillStatus.PAID

            else:
                bill.status = BillStatus.PARTIALLY_PAID
        
        db.commit()
        db.refresh(payment)
        
        return payment, False

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while creating payment"
        )

    except Exception:
        db.rollback()
        raise 

def get_appointment_payment_receipt(db: Session, payment_id: int):
    try:
        payment = exit_data(db, Payment, payment_id)

        if payment.status != PaymentStatus.SUCCESS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Receipt available only for successful payments"
            )
        data = {
            "receipt_number": f"RCP-{payment.id:06d}",
            "appointment_number": f"APT-{payment.appointment_id:06d}",
            "payment_type": "Appointment Fee",
            "payment_id": payment.id,
            "amount": payment.amount,
            "status": payment.status,
            "payment_date": payment.created_at

        }
        return data

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while creating payment"
        )

    except Exception:
        db.rollback()
        raise    

def get_bill_payments(db: Session, bill_id: int):
    try:
        bill = exit_data(db, Bill, bill_id)

        return bill.payments

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while creating payment"
        )

    except Exception:
        db.rollback()
        raise   