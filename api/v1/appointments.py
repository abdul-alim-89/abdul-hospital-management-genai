from typing import Annotated
from fastapi import APIRouter, HTTPException, status, Depends, Response, Header
from sqlalchemy.orm import Session
from db.database import get_db
from models.users import User
from schemas.appointments import GetTimeSlots, CreateAppointment
from services.appointments_service import (get_available_time_slots, 
                                           create_appointment_in_db, 
                                           change_appointment_status_in_db,
                                           get_all_appointment_from_db,
                                           get_single_appointment_from_db,
                                           get_appointment_receipt_from_db)
from core.deps import get_current_user, require_role, pagination_deps
from schemas.roles import RoleName
from schemas.appointments import AppointmentStatusUpdate, AppointmentStatus
from schemas.payments import CreatePayment
from services.payment_service import process_appointment_payment
from pdf.receipt import build_receipt_pdf
from schemas.response import SuccessResponse
from schemas.appointments import AppointstatuOut, AppointmentOut, FullAppointmentOut

router = APIRouter(tags=["Appointments"])

# @router.post("/time-slots",
#              dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
# def get_time_slots(payload: GetTimeSlots, db: Annotated[Session, Depends(get_db)]):
#     id = payload.doctor_id
#     ap_date = payload.appointment_date
#     return get_available_time_slots(db, id, ap_date)

@router.patch("/{appointment_id}/status",
              response_model=SuccessResponse[AppointstatuOut],
              dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def change_appointment_status(appointment_id: int, 
                              payload: AppointmentStatusUpdate,
                              db: Annotated[Session, Depends(get_db)]
                              ):
    appointment = change_appointment_status_in_db(db, appointment_id, payload)
    # return appointment
    return SuccessResponse(
        message="Appointment status changed successfully",
        data=appointment
    )

@router.post("/", 
             status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[AppointstatuOut],
             dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def create_appointment(payload: CreateAppointment, 
                       db:Annotated[Session, Depends(get_db)],
                       current_user: Annotated[User, Depends(get_current_user)]):
    
    if current_user.role.name not in {RoleName.Admin, RoleName.Receptionist}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied"
        )
    user_id = current_user.id
    appointment = create_appointment_in_db(db, payload, user_id)
    return SuccessResponse(
        message="Appointment created successfully",
        data=appointment
    )

@router.get("/",
            response_model=SuccessResponse[list[FullAppointmentOut]],
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_all_appointments(db: Annotated[Session, Depends(get_db)],
                         pagination: pagination_deps,
                         status: AppointmentStatus = None,):

    appointments = get_all_appointment_from_db(db, pagination, status)
    return SuccessResponse(
        message="All appointments fetch successfully",
        data=appointments
    )

@router.get("/{appointment_id}",
            response_model=SuccessResponse[AppointmentOut],
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_appointment_by_id(appointment_id: int, db: Annotated[Session, Depends(get_db)]):

    appointment = get_single_appointment_from_db(db, ap_id=appointment_id)
    return SuccessResponse(
        message="Appointment fetch successfully",
        data=appointment
    )


@router.post("/{appointment_id}/payment", 
             status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def create_appointment_payment(appointment_id: int,
                               idempotency_key: Annotated[str, Header(...)],
                               payload: CreatePayment,
                               db: Annotated[Session, Depends(get_db)],
                               response: Response):
    data, replayed = process_appointment_payment(db, idempotency_key, appointment_id, payload)
    if replayed:
        response.headers["Idempotent-Replayed"] = "true"

    return data

@router.get("/{appointment_id}/receipt",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_appointment_receipt(appointment_id: int, db: Annotated[Session, Depends(get_db)]):
    return get_appointment_receipt_from_db(db, appointment_id=appointment_id)

@router.get("/{appointment_id}/receipt/pdf",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_appointment_receipt(appointment_id: int,
                            response: Response, 
                            db: Annotated[Session, Depends(get_db)]):
    data = get_appointment_receipt_from_db(db, appointment_id=appointment_id)
    pdf_bytes = build_receipt_pdf(data)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="receipt-{appointment_id}.pdf"'},
    )

