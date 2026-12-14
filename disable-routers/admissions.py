from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db.database import get_db
from schemas.admissions import AdmissionStatus, CreateAdmission
from services.admission_service import (
    change_admission_status,
    create_admission_in_db,
    get_admission_by_id,
    get_all_admission_from_db,
)
from services.billing_service import generate_final_bill, get_admission_bill_from_db

router = APIRouter(tags=["Admissions"])

@router.post("/")
def create_admission(payload: CreateAdmission, db: Annotated[Session, Depends(get_db)]):
    return create_admission_in_db(db, payload=payload)

@router.get("/")
def get_all_admissions(db: Annotated[Session, Depends(get_db)], status: AdmissionStatus | None = None):
    return get_all_admission_from_db(db, status=status)

@router.get("/{admission_id}")
def get_single_admission(admission_id: int, db: Annotated[Session, Depends(get_db)]):
    return get_admission_by_id(db, admission_id=admission_id)

@router.patch("/{admission_id}/discharge")
def admission_discharge(admission_id:int, db: Annotated[Session, Depends(get_db)]):
    return change_admission_status(db, admission_id=admission_id)

@router.get("/{admission_id}/bill")
def get_admission_bill(admission_id: int, db: Annotated[Session, Depends(get_db)]):
    return get_admission_bill_from_db(db, admission_id=admission_id)

@router.get("/{admission_id}/finalize-bill")
def admission_final_bill(admission_id: int, db: Annotated[Session, Depends(get_db)]):
    return generate_final_bill(db, admission_id=admission_id)

@router.get("/{admission_id}/discharge-summary")
def get_admission_discharge_summary():
    pass


