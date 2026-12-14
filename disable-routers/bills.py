from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy.orm import Session

from db.database import get_db
from schemas.bill_items import CreateBillItem
from schemas.payments import CreatePayment
from services.billing_service import create_bill_item_in_db, get_bill_by_id
from services.payment_service import create_payment_in_db

# from core.idempotency import indemptx_redis

router = APIRouter(tags=["Bills"])

@router.post("/{bill_id}/item")
def create_bill_item(bill_id:int, payload: CreateBillItem, db: Annotated[Session, Depends(get_db)]):
    return create_bill_item_in_db(db, bill_id=bill_id, payload=payload)

@router.get("/{bill_id}/items")
def get_bill_items():
    pass

@router.get("/{bill_id}")
def get_single_bill(bill_id: int, db: Annotated[Session, Depends(get_db)]):
    return get_bill_by_id(db, bill_id=bill_id)

@router.post("/{bill_id}/payment")
def create_bill_payment(bill_id: int, 
                        payload: CreatePayment, 
                        db: Annotated[Session, Depends(get_db)],
                        response: Response,
                        idempotency_key: Annotated[str, Header(...)]):

    data, replayed = create_payment_in_db(db, 
                                idempotency_key=idempotency_key,
                                bill_id=bill_id, 
                                payload=payload
                                )
    if replayed:
        response.headers["Idempotent-Replayed"] = "true"

    return data

@router.get("/{bill_id}/payment")
def get_bill_payments(bill_id: int, db: Annotated[Session, Depends(get_db)]):
    pass

@router.get("{bill_id}/receipt")
def get_bill_receipt():
    pass



