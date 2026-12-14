from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db.database import get_db
from services.payment_service import (
    get_appointment_receipt_from_db,
)

router = APIRouter(tags=["Payments"])

@router.get("/{appointment_id}/receipt")
def get_appointment_receipt(appointment_id: int, db: Annotated[Session, Depends(get_db)]):

    return get_appointment_receipt_from_db(db, apt_id=appointment_id)

@router.get("/{payment_id}/receipt")
def get_payment_receipt():
    pass

