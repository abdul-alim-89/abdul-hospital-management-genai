from typing import Annotated
from fastapi import APIRouter, Depends, Header, Response, status
from sqlalchemy.orm import Session
from db.database import get_db
from schemas.payments import CreatePayment
from services.payment_service import create_payment_in_db, get_bill_payments
from schemas.bill_items import CreateBillItem
from services.billing_service import create_bill_item_in_db, get_bill_by_id, create_bill_discount
from core.deps import require_role
from schemas.roles import RoleName
from schemas.response import SuccessResponse
from schemas.bills import BillDiscount

router = APIRouter(tags=["Bills"])

@router.post("/{bill_id}/item",
             status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def create_bill_item(bill_id:int, payload: CreateBillItem, db: Annotated[Session, Depends(get_db)]):
    item = create_bill_item_in_db(db, bill_id=bill_id, payload=payload)
    return item
    # return SuccessResponse(
    #     message="item successfully added",
    #     data=item

    # )

# @router.get("/{bill_id}/items",
#             dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
# def get_bill_items():
#     pass

@router.get("/{bill_id}",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_single_bill(bill_id: int, db: Annotated[Session, Depends(get_db)]):
    return get_bill_by_id(db, bill_id=bill_id)

@router.post("/{bill_id}/payment",
             status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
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

@router.get("/{bill_id}/payment",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def bill_payments(bill_id: int, db: Annotated[Session, Depends(get_db)]):
    return get_bill_payments(db, bill_id=bill_id)

@router.post("/{bill_id}/discount",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def bill_discount(bill_id: int,
                  discount: BillDiscount,
                  db: Annotated[Session, Depends(get_db)]):
    return create_bill_discount(db, bill_id=bill_id, payload=discount)


