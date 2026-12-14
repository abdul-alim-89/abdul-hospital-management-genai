from decimal import Decimal
from datetime import date
from typing import Annotated
from sqlalchemy import select, or_
from sqlalchemy.orm import Session, joinedload, selectinload
from fastapi import APIRouter, Query, HTTPException, Depends, status, Path, Response
from schemas.doctors import CreateDoctor, DoctorOut, SingleDoctor, UpdateDoctor, DoctorStatusUpdate, Day, DepartmentName, DoctorFilterParams, UpdateAvailbiliy
from db.database import get_db
from models.doctors import Doctor, Availability
from models.departments import Department
from sqlalchemy.exc import SQLAlchemyError
from schemas.roles import RoleName
from core.deps import require_role
from core.redis_service import set_cached_data, get_cached_data, delete_cache_pattern
from schemas.response import SuccessResponse
from core.exceptions import DoctorNotFound
from services.appointments_service import get_available_time_slots, get_doctor_appointments
from services.doctor_service import get_filtered_doctors, get_doctor_by_id

router = APIRouter(tags=["Doctors"])

def doctor_exits(db: Session, 
                 id: int | None = None, 
                 email: str | None = None, 
                 phone: str | None = None):
     if id is not None:
          doctor = db.scalars(select(Doctor).where(
          Doctor.id == id)).first()
          return doctor
     
     if email is not None:
        doctor = db.scalars(select(Doctor).where(Doctor.email == email)).first()
        return doctor
     
     if phone is not None:
        doctor = db.scalars(select(Doctor).where(Doctor.phone == phone)).first()
        return doctor

@router.get("/",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))],
            response_model=SuccessResponse[list[DoctorOut]])
def get_doctors(
    db: Annotated[Session, Depends(get_db)],
    filter: Annotated[DoctorFilterParams, Query()],
    response: Response
    ):
    doctors, cache_status = get_filtered_doctors(db, filter)
    response.headers["X-Cache"] = cache_status
    return SuccessResponse(
        message="Doctor fetch successfully",
        data=doctors
    )


@router.get("/{doctor_id}",
            summary="Get Doctor Details",
            description="Retrieve doctor details using a unique doctor ID.",
            response_model=SuccessResponse[SingleDoctor],
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))],
            responses={
        200: {
            "description": "Doctor retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Doctor fetched successfully",
                        "data": {
                            "id": 1,
                            "first_name": "Rahul",
                            "last_name": "Sharma",
                            "specialization": "Cardiologist"
                        }
                    }
                }
            }
        },
        404: {
            "description": "Doctor not found",
            "content": {
                "application/json": {
                    "example": {
                        "success": False,
                        "message": "Doctor not found",
                        "error": {
                            "code": "DOCTOR_NOT_FOUND",
                            "details": None
                        }
                    }
                }
            }
        }
    }
            )
def get_single_doctor(doctor_id: int,
                      response: Response,
                      db: Annotated[Session, Depends(get_db)]):
    
    doctor, cache_status = get_doctor_by_id(db, doctor_id)

    response.headers["X-Cache"] = cache_status

    return SuccessResponse(
        message="Doctor fetch successfully",
        data=doctor
    )

@router.post("/",
             dependencies=[Depends(require_role(RoleName.Admin))],
             response_model=SuccessResponse[DoctorOut],
             status_code=status.HTTP_201_CREATED)
def create_doctor(doctor_data: CreateDoctor, db: Annotated[Session, Depends(get_db)]):

    doctor_exits = db.scalars(
        select(Doctor).where(
            or_(
                Doctor.email == doctor_data.email,
                Doctor.phone == doctor_data.phone))
                ).first()

    if doctor_exits is not None:
        raise HTTPException(
            status_code=409,
            detail="doctor already exit with this email or phone"
        )
   
    department_exit = db.get(Department, doctor_data.department_id)

    if department_exit is None:
            raise HTTPException(
                status_code=404,
                detail="department not found"
            )
    
    new_doctor = Doctor(
        first_name=doctor_data.first_name,
        last_name=doctor_data.last_name,
        email=doctor_data.email,
        phone=doctor_data.phone,
        specialization=doctor_data.specialization,
        department_id=doctor_data.department_id,
        experience=doctor_data.experience,
        fees=doctor_data.fees
        )
    
    try:
        db.add(new_doctor)
        db.flush()

        if doctor_data.availbilty:
             for item in doctor_data.availbilty:
                  db.add(Availability(
                       doctor_id=new_doctor.id,
                       day=item.day,
                       start_time=item.start_time,
                       end_time=item.end_time
                  ))
        db.commit()
        db.refresh(new_doctor)
        delete_cache_pattern("doctor:lists:*")

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
             detail="An error occurred while creating the doctor"
                    )
    return SuccessResponse(
        message="Doctor Created Successfully",
        data=new_doctor
    )
    
@router.put("/{doctor_id}", 
            dependencies=[Depends(require_role(RoleName.Admin))],
            response_model=SuccessResponse[DoctorOut]
            )
def update_doctor(doctor_id: Annotated[int, Path(gt=0)],
                  doctor_data: UpdateDoctor,
                   db: Annotated[Session, Depends(get_db)]):
    try:
        doctor = doctor_exits(db, id=doctor_id)
        if doctor is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="doctor not found"
            )
        update_data = doctor_data.model_dump(
            exclude_unset=True,
            exclude_none=True,
            exclude={"availability"})

        update_email = update_data.get("email", None)

        if update_email is not None:
            exit_doctor = doctor_exits(db, email=update_email)
            if exit_doctor is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="doctor already exit with email"
                )
            
        updated_phone = update_data.get("phone", None)

        if updated_phone is not None:
            exit_doctor = doctor_exits(db, phone=updated_phone)
            if exit_doctor is not None and exit_doctor.id != doctor_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="doctor already exit with phone number"
                )
            
        for key, value in update_data.items():
            setattr(doctor, key, value)

        if doctor_data.availbilty is not None:
            for data in doctor_data.availbilty:
                availability = db.scalars(
                    select(Availability).where(
                            Availability.id == data.id,
                            Availability.doctor_id == doctor_id
                    )
                ).first()
                if availability is None:
                     db.add(Availability(
                          doctor_id=doctor_id,
                          day=data.day,
                          start_time=data.start_time,
                          end_time=data.end_time
                     ))
                else:
                    availability.day = data.day
                    availability.start_time = data.start_time
                    availability.end_time = data.end_time

        db.commit()
        db.refresh(doctor)
        delete_cache_pattern("doctor:lists:*")
        delete_cache_pattern(f"doctor:{doctor_id}")

    except SQLAlchemyError:
         db.rollback()
         raise HTTPException(
                      status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                      detail="An error occurred while updating the doctor"
                             )
    return SuccessResponse(
        message="Doctor update successfully",
        data=doctor
    )

@router.patch("/{doctor_id}/status",
              response_model=SuccessResponse[DoctorOut], 
              dependencies=[Depends(require_role(RoleName.Admin))])
def update_doctor_status(doctor_id: int, payload: DoctorStatusUpdate, db: Annotated[Session, Depends(get_db)]):
    doctor = doctor_exits(db, id=doctor_id)

    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="doctor not found"
        )
    try:
        doctor.is_active = payload.is_active
        db.commit()
        db.refresh(doctor)
        delete_cache_pattern("doctor:lists:*")
        delete_cache_pattern(f"doctor:{doctor_id}")
        
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while updating the doctor")
    return SuccessResponse(
        message="Status updated successfully",
        data=doctor
    )

@router.delete("/{doctor_id}",
               dependencies=[Depends(require_role(RoleName.Admin))],
               status_code=status.HTTP_204_NO_CONTENT)
def delete_doctor(doctor_id: int, db: Annotated[Session, Depends(get_db)]):
    doctor = doctor_exits(db, id=doctor_id)

    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="doctor not found"
        )
    try:
        db.delete(doctor)
        db.commit()
        delete_cache_pattern("doctor:lists:*")
        delete_cache_pattern(f"doctor:{doctor_id}")
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="An error occurred while deleting the doctor")
    return SuccessResponse(
        message="Doctor deleted successfully",
        data=None
    )

@router.get("/{doctor_id}/availability",
            dependencies=[Depends(require_role(RoleName.Admin))],
            response_model=SuccessResponse[list[UpdateAvailbiliy]])
def get_doctor_availability(doctor_id: int, db: Annotated[Session, Depends(get_db)]):
    doctor = doctor_exits(db, id=doctor_id)

    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="doctor not found"
        )
    try:
        stmt = select(Doctor).where(
            Doctor.id == doctor_id
            ).options(selectinload(Doctor.availabilities))
        result = db.scalars(stmt).first()

        availabilities =  result.availabilities
        return SuccessResponse(
            message="Doctor availabilities fetch successfully",
            data=availabilities
        )

    except SQLAlchemyError:
        raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="An error occurred while deleting the doctor")

@router.get("/{doctor_id}/slots", dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def get_doctor_slots(doctor_id: int,
                     db: Annotated[Session, Depends(get_db)],
                     date: date = Query(default=date.today())
                     ):
    doctor_slots = get_available_time_slots(db, doctor_id=doctor_id, ap_date=date)
    return SuccessResponse(
        message="Doctor slots fetch successfully",
        data=doctor_slots
    )

@router.get("/{doctor_id}/appointments",
            summary="Get Doctor Appointments by Date",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def doctor_appointments_list(doctor_id: int, 
                             db: Annotated[Session, Depends(get_db)], 
                             from_date: date = date.today(),
                             to_date: date = None):
    appointments = get_doctor_appointments(db, doctor_id, from_date, to_date)

    return SuccessResponse(
        message="Doctor appointments fetch successfully",
        data=appointments
    )