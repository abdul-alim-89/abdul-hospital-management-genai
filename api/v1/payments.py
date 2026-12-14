from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.database import get_db
from services.payment_service import get_appointment_receipt_from_db
from schemas.roles import RoleName
from core.deps import require_role

router = APIRouter(tags=["Payments"])

@router.get("/", dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def all_payments():
    pass

@router.get("/{payment_id}", dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def single_payment():
    pass

@router.get("/{payment_id}/receipt",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_payment_receipt():
    pass


