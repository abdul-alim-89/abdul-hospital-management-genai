from typing import Annotated
from fastapi import APIRouter, status, Depends
from sqlalchemy.orm import Session
from db.database import get_db
from core.deps import  require_role, pagination_deps
from schemas.roles import RoleName
from schemas.admissions import CreateAdmission, AdmissionStatus
from services.admission_service import (create_admission_in_db, 
                                        get_admission_by_id, 
                                        get_all_admission_from_db,
                                        change_admission_status)
from services.billing_service import get_admission_bill_from_db, generate_final_bill

router = APIRouter(tags=["Admissions"])

@router.post("/", 
             status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def create_admission(payload: CreateAdmission, db: Annotated[Session, Depends(get_db)]):
    return create_admission_in_db(db, payload=payload)

@router.get("/",
            status_code=status.HTTP_200_OK,
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_all_admissions(db: Annotated[Session, Depends(get_db)],
                       paginaion: pagination_deps,
                       status: AdmissionStatus | None = None):
    return get_all_admission_from_db(db, paginaion, status=status)

@router.get("/{admission_id}",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_single_admission(admission_id: int, db: Annotated[Session, Depends(get_db)]):
    return get_admission_by_id(db, admission_id=admission_id)

@router.patch("/{admission_id}/discharge",
              dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def admission_discharge(admission_id:int, db: Annotated[Session, Depends(get_db)]):
    return change_admission_status(db, admission_id=admission_id)

@router.get("/{admission_id}/bill",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_admission_bill(admission_id: int, db: Annotated[Session, Depends(get_db)]):
    return get_admission_bill_from_db(db, admission_id=admission_id)

@router.post("/{admission_id}/finalize-bill",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def admission_final_bill(admission_id: int, db: Annotated[Session, Depends(get_db)]):
    return generate_final_bill(db, admission_id=admission_id)

# @router.get("/{admission_id}/discharge-summary",
#             dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
# def get_admission_discharge_summary():
#     pass


