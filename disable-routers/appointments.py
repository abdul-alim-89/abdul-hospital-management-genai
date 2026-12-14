from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from core.deps import get_current_user, require_role
from db.database import get_db
from models.users import User
from schemas.appointments import (
    AppointmentStatusUpdate,
    CreateAppointment,
    GetTimeSlots,
)
from schemas.payments import CreatePayment
from schemas.roles import RoleName
from services.appointments_service import (
    change_appointment_status_in_db,
    create_appointment_in_db,
    get_all_appointment_from_db,
    get_appointment_receipt_from_db,
    get_available_time_slots,
    get_single_appointment_from_db,
)
from services.payment_service import process_appointment_payment

router = APIRouter(tags=["Appointments"])

@router.post("/time-slots")
def get_time_slots(payload: GetTimeSlots, db: Annotated[Session, Depends(get_db)]):
    id = payload.doctor_id
    ap_date = payload.appointment_date
    return get_available_time_slots(db, id, ap_date)

@router.patch("/{appointment_id}/status", dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def change_appointment_status(appointment_id: int, 
                              payload: AppointmentStatusUpdate,
                              db: Annotated[Session, Depends(get_db)]
                              ):
    return change_appointment_status_in_db(db, appointment_id, payload)

@router.post("/", status_code=status.HTTP_201_CREATED)
def create_appointment(payload: CreateAppointment, 
                       db:Annotated[Session, Depends(get_db)],
                       current_user: Annotated[User, Depends(get_current_user)]):
    
    if current_user.role.name not in {RoleName.Admin, RoleName.Receptionist}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied"
        )
    user_id = current_user.id
    return create_appointment_in_db(db, payload, user_id)

@router.get("/")
def get_all_appointments(db: Annotated[Session, Depends(get_db)]):

    return get_all_appointment_from_db(db)

@router.get("/{appointment_id}")
def get_appointment_by_id(appointment_id: int, db: Annotated[Session, Depends(get_db)]):

    return get_single_appointment_from_db(db, ap_id=appointment_id)


@router.post("/{appointment_id}/payment", status_code=201)
def create_appointment_payment(appointment_id: int,
                               payload: CreatePayment,
                               db: Annotated[Session, Depends(get_db)]):
    return process_appointment_payment(db, appointment_id, payload)

@router.get("/{appointment_id}/receipt")
def get_appointment_receipt(appointment_id: int, db: Annotated[Session, Depends(get_db)]):
    return get_appointment_receipt_from_db(db, appointment_id=appointment_id)

