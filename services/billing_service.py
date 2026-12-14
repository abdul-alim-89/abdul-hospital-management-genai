from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from models.admissions import Admission
from models.bill_items import BillItem
from models.bills import Bill
from models.services import Services
from core.exceptions import BillNotFound
from sqlalchemy import select, func
from schemas.admissions import AdmissionStatus
from schemas.bills import BillStatus, BillDiscount
from services.common import exit_data, get_bill_total


def day_diff(admission_date):
    now = datetime.now(timezone.utc)
    duration = now - admission_date
    days = max(1, round(duration.total_seconds() / 86400))

    return days

def create_bill_item_in_db(db: Session, bill_id:int, payload):
    try:
        stmt = (select(Bill)
                .where(Bill.id == bill_id)
                .with_for_update())

        bill = db.scalar(stmt)

        if bill.status != BillStatus.DRAFT:
            raise HTTPException(
                status_code=409,
                detail="Cannot add items to a finalized or paid bill"
            )
        
        service_id = payload.service_id
        quantity = payload.quantity

        service = exit_data(db, Services, service_id)
        
        unit_price = service.price

        bill_item = BillItem(
            bill_id=bill_id,
            service_id=service_id,
            qunatity=quantity,
            unit_price=unit_price
        )

        db.add(bill_item)
        db.flush()

        # bill.sub_total = bill.sub_total + item_amount
        # bill.total_amount = bill.sub_total - bill.discount
        # bill.remaining_amount = bill.total_amount - bill.paid_amount
        sub_total = get_bill_total(db, bill_id=bill_id)
        bill.sub_total = sub_total
        bill.total_amount = sub_total - bill.discount
        bill.remaining_amount = bill.total_amount - bill.paid_amount

        if bill.total_amount < Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bill discount exceeds subtotal"
            )
        
        db.commit()
        db.refresh(bill_item)

        return bill_item

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while creating bill items."
        )

    except Exception:
        db.rollback()
        raise

def get_bill_by_id(db: Session, bill_id:int):
    try:

        bill = exit_data(db, Bill, bill_id)

        stmt = select(Bill).where(
            Bill.id == bill_id
            ).options(
                selectinload(Bill.bill_items)
            )
        bill = db.scalars(stmt).first() 

        return bill

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while creating bill items."
        )

    except Exception:
        db.rollback()
        raise

def generate_final_bill(db, admission_id:int):
    try:

        admission = exit_data(db, Admission, admission_id)

        if admission.status != AdmissionStatus.ADMITTED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Patient is not currently admitted"
            )

        bill = db.scalar(select(Bill).where(
            Bill.admission_id == admission.id
            ).with_for_update())

        if bill is None:
            raise BillNotFound()
        
        if bill.status != BillStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bill is already finalized or cannot be finalized"
            )

        if bill.status == BillStatus.PAID:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bill already paid"
            )
      

        ward_item = db.scalars(select(BillItem).where(
            BillItem.bill_id == bill.id,
            BillItem.ward_id == admission.ward_id
            )).first()
        
        if ward_item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ward bill item not found"
            )
        
        days = day_diff(admission_date=admission.admission_date)
        old_ward_amount = ward_item.qunatity * ward_item.unit_price

        ward_item.qunatity = days
        db.flush()

        sub_total = get_bill_total(db, bill_id=bill.id)

        bill.sub_total = sub_total

        bill.total_amount = sub_total - bill.discount
        bill.remaining_amount = bill.total_amount - bill.paid_amount

        if bill.total_amount < Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Discount exceeds subtotal"
            )

        if bill.remaining_amount < Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Advance payment exceeds final bill amount"
            )

        if bill.remaining_amount == Decimal("0.00"):
            bill.status = BillStatus.PAID

        elif bill.paid_amount > Decimal("0.00"):
            bill.status = BillStatus.PARTIALLY_PAID

        else:
            bill.status = BillStatus.FINALIZED

        db.commit()
        db.refresh(bill)

        stmt = select(BillItem).where(
                    BillItem.bill_id == bill.id
                ).options(
                    selectinload(BillItem.ward),
                    selectinload(BillItem.service)
                )
        
        bill_items = db.scalars(stmt).all()

        # return bill_items

        item_data = []
        group_data = {}
        for item in bill_items:
            if item.ward_id is not None:
                item_data.append(
                    {
                    "id": item.ward_id,
                    "name": f"Ward charges ({item.ward.ward_name})",
                    "quantity": item.qunatity,
                    "unit_price": item.unit_price,
                    "total": (item.qunatity * item.unit_price)
                    }
                )
            else:
                key = item.service_id

                if key in group_data:
                    group_data[key]["quantity"] += item.qunatity
                    group_data[key]["total"] += group_data[key]["unit_price"] * item.qunatity

                else:
                    group_data[key] = {
                        "id": item.service_id,
                        "name": item.service.service_name,
                        "quantity": item.qunatity,
                        "unit_price": item.unit_price,
                        "total": (item.qunatity * item.unit_price)
                        }
        item_data.extend(group_data.values())

        data = {
            "bill_id": bill.id,
            "bill_number": bill.bill_number,
            "admission_id": bill.admission_id,
            "ward_days": days,
            "sub_total": bill.sub_total,
            "discount": bill.discount,
            "total_amount": bill.total_amount,
            "paid_amount": bill.paid_amount,
            "remaining_amount": bill.remaining_amount,
            "status": bill.status,
            "items": item_data
        }

        return data


    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while creating bill items."
        )

    except Exception:
        db.rollback()
        raise   

def get_admission_bill_from_db(db: Session, admission_id: int):
    try:

        admission = exit_data(db, Admission, admission_id)

        stmt = select(Bill).where(
            Bill.admission_id == admission_id
            ).options(
                selectinload(Bill.bill_items)
            )
        bill = db.scalars(stmt).first()

        if bill is None:
            raise BillNotFound()
        
        days = day_diff(admission_date=admission.admission_date)

        patient = admission.patient

        item_data = []
        group_data = {}
        ward_total = Decimal("0.00")
        stored_ward_total = Decimal("0.00")
        for item in bill.bill_items:
            if item.ward_id is not None:

                stored_ward_total += (item.qunatity * item.unit_price)
                quantity = (days if bill.status == BillStatus.DRAFT else item.qunatity)
                item_total = quantity * item.unit_price
                ward_total += item_total

                item_data.append(
                    {
                        "id": item.ward_id,
                        "name": f"Ward charges ({item.ward.ward_name})",
                        "quantity": quantity,
                        "unit_price": item.unit_price,
                        "total": item_total
                        }
                    )
            else:
                key = item.service_id
                if key in group_data:
                    group_data[key]["quantity"] += item.qunatity
                    group_data[key]["total"] += group_data[key]["unit_price"] * item.qunatity
        
                else:
                    group_data[key] = {
                        "id": item.service_id,
                        "name": item.service.service_name,
                        "quantity": item.qunatity,
                        "unit_price": item.unit_price,
                        "total": (item.qunatity * item.unit_price)
                        }
        item_data.extend(group_data.values())
        if bill.status == BillStatus.DRAFT:
            additional_ward_charge = (ward_total - stored_ward_total)
            new_sub_total = (bill.sub_total + additional_ward_charge)
            new_total_amount = (bill.total_amount + additional_ward_charge)
            new_remaining_amount = (new_total_amount - bill.paid_amount)
        else:
            new_sub_total = bill.sub_total
            new_total_amount = bill.total_amount
            new_remaining_amount = bill.remaining_amount
        data = {
            "bill_id":bill.id,
            "bill_number":bill.bill_number,
            "status": bill.status,
            "notes": bill.note,
            "ward_days": days,
            "admission_id": admission_id,
            "patient": {
                "id": patient.id,
                "code": f"#{patient.patient_code}",
                "name": f"{patient.first_name} {patient.last_name}"
            },
            "items": item_data,
            "sub_total":new_sub_total,
            "discount": bill.discount,
            "total_amount": new_total_amount,
            "paid_amount": bill.paid_amount,
            "remaining_amount": new_remaining_amount
        }

        return data

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while creating bill items."
        )

    except Exception:
        db.rollback()
        raise  

def create_bill_discount(
        db: Session,
        bill_id: int,
        payload: BillDiscount):
    try:

        stmt = (select(Bill).where(Bill.id == bill_id).with_for_update())

        bill = db.scalar(stmt)

        if bill is None:
            raise BillNotFound()
        
        if bill.status != BillStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Discount can only be applied to draft bills"
            )

        discount = payload.discount
        subtotal = bill.sub_total

        if discount > subtotal:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Discount cannot exceed bill subtotal"
            )

        total_amount = subtotal - discount

        if total_amount < bill.paid_amount:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Discount cannot make total less than paid amount"
            )

        bill.discount = discount
        bill.total_amount = total_amount
        bill.remaining_amount = total_amount - bill.paid_amount

        db.commit()
        db.refresh(bill)

        return bill

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        raise
