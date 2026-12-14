from typing import Annotated
from fastapi import APIRouter, status, Depends, Query
from sqlalchemy.orm import Session
from schemas.patients import PatientsOut, PatientCreate, PatientUpdate
from pydantic import Field
from db.database import get_db
from services.patient_service import ( create_patient_in_db, get_single_patient_from_db,
get_all_patients_from_db,
delete_patient_in_db,
update_patient_in_db)
from services.appointments_service import get_patient_appointments_from_db
from services.admission_service import get_patient_admission_from_db
from schemas.roles import RoleName
from core.deps import require_role
from core.logging_config import get_logger
from schemas.response import SuccessResponse
from schemas.appointments import AppointmentOut
from schemas.pagination import PaginatedResponse
from schemas.patients import PatientFilterParams
from schemas.admissions import PatientAdmissionList

logger = get_logger(__name__)

router = APIRouter(tags=["Patients"])

@router.post("/", 
             dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))], 
             response_model=SuccessResponse[PatientsOut], 
             status_code=status.HTTP_201_CREATED)
def create_patient(patient_data: PatientCreate, db: Annotated[Session, Depends(get_db)]):

    logger.info("patient_creation_started")

    patient = create_patient_in_db(db, patient_data)

    logger.info(
        "patient_creation_completed",
        patient_id=patient.id
        )


    return SuccessResponse(
        message="Patient created successfully",
        data=patient
    )

@router.get("/{patient_id}", 
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))],
            response_model=SuccessResponse[PatientsOut]
            )
def get_single_patient(patient_id: int,
                       db: Annotated[Session, Depends(get_db)]):
    
    logger.info("patient_fetch_started", patient_id=patient_id)

    patient =  get_single_patient_from_db(db, patient_id)

    logger.info("patient_fetch_completed", patient_id=patient_id)

    return SuccessResponse(
        message="Patient fetched successfully",
        data=patient
    )

@router.get("/", dependencies=[Depends(
        require_role(RoleName.Admin, RoleName.Receptionist))], 
        response_model=SuccessResponse[PaginatedResponse[PatientsOut]])
def get_all_patients(db: Annotated[Session, Depends(get_db)],
                     filter: Annotated[PatientFilterParams, Query()]
                     ):
   
    logger.info("patient_fetch_started")

    patients, total_count = get_all_patients_from_db(db, filter=filter)

    logger.info("patient_fetch_completed")


    data = PaginatedResponse(
        total=total_count,
        page=filter.page,
        limit=filter.limit,
        items=patients
    )

    return SuccessResponse(
        message="All patients fetch successfully",
        data=data
    )

@router.put("/{patient_id}", 
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))],
            response_model=SuccessResponse[PatientsOut]
            )
def update_patient(patient_id: Annotated[int, Field(gt=0)],
                   patient_data: PatientUpdate,
                   db: Annotated[Session, Depends(get_db)]):
    
    logger.info("patient_update_started", patient_id=patient_id)

    patient = update_patient_in_db(db, patient_data, patient_id)

    logger.info("patient_update_completed", patient_id=patient_id)

    return SuccessResponse(
        message="Patient update successfully",
        data=patient
    )

@router.delete("/{patient_id}", 
               dependencies=[Depends(require_role(RoleName.Admin))],
               status_code=status.HTTP_204_NO_CONTENT)
def delete_patient(patient_id: int, db: Annotated[Session, Depends(get_db)]):
    return delete_patient_in_db(db, patient_id)

@router.get("/{patient_id}/appointments",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))],
            response_model=SuccessResponse[list[AppointmentOut]])
def get_patient_appointment(patient_id: int, db: Annotated[Session, Depends(get_db)]):
    appointments = get_patient_appointments_from_db(db, patient_id=patient_id)

    # return appointments

    return SuccessResponse(
        message="Patient appointment fetch successfully",
        data=appointments
    )

@router.get("/{patient_id}/admissions",
            response_model=SuccessResponse[list[PatientAdmissionList]],
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_patient_admissions(patient_id: int, db: Annotated[Session, Depends(get_db)]):
    admission = get_patient_admission_from_db(db, patient_id=patient_id)

    return SuccessResponse(
        message="Patient admission fetch successfully",
        data=admission
    )
