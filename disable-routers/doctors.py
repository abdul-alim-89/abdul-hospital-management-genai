from decimal import Decimal
from typing import Annotated

from api.v1.deps import pagination_deps, require_role
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload, selectinload

from core.exceptions import DoctorNotFound
from core.redis_service import delete_cache_pattern, get_cached_data, set_cached_data
from db.database import get_db
from models.departments import Department
from models.doctors import Availability, Doctor
from schemas.doctors import (
    CreateDoctor,
    Day,
    DoctorOut,
    DoctorStatusUpdate,
    SingleDoctor,
    UpdateDoctor,
)
from schemas.response import SuccessResponse
from schemas.roles import RoleName

router = APIRouter(tags=["Doctors"])

REDIS_EXP = 15 * 60

def doctor_exits(db: Session, id: int | None = None, email: str | None = None, phone: str | None = None):
    if id is not None:
          stmt = select(Doctor).where(Doctor.id == id)
    elif email is not None:
        stmt = select(Doctor).where(Doctor.email == email)
    elif phone is not None:
        stmt = select(Doctor).where(Doctor.phone == phone)
    else:
        return None

    result = db.scalars(stmt).first()
    return result
    
          
     

@router.get("/filter/",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist, RoleName.Lab_technician))],
            response_model=list[DoctorOut])
def filter_doctor(
    db: Annotated[Session, Depends(get_db)],
    q: str = Query(default=None, min_length=2, pattern=r"^[a-zA-Z]+$"),
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    availbilty: Day | None = None,
    limit: int = 10,
    page: int = 1
    ):
    stmt = select(Doctor).options(
        joinedload(Doctor.department),
        selectinload(Doctor.availabilities)
    )
    skip = (page - 1) * limit
    if q is not None:
        q = q.lower().strip()
        stmt = stmt.where(or_(
            Doctor.first_name.ilike(f"%{q}%"),
            Doctor.last_name.ilike(f"%{q}%")
        ))

    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Min price should not be greater than max price"
            )

    if min_price is not None:
        stmt = stmt.where(Doctor.fees >= min_price)

    if max_price is not None:
        stmt = stmt.where(Doctor.fees <= max_price)

    if availbilty is not None:
        stmt = stmt.where(Doctor.availabilities.any(Availability.day == availbilty))
    


    stmt = stmt.where(Doctor.is_active == True).order_by(Doctor.created_at).limit(limit).offset(skip)
    result = db.scalars(stmt).unique().all()
    return result

@router.get("/{doctor_id}",
            response_model=SuccessResponse[SingleDoctor],
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))],
            )
def get_single_doctor(doctor_id: int,
                      response: Response,
                      db: Annotated[Session, Depends(get_db)]):
     redis_key = f"doctor:{doctor_id}"

     cache_data = get_cached_data(redis_key)

     if cache_data is not None:
         response.headers["X-Cache"] = "HIT"
         return SuccessResponse(
             message="Doctor fetched successfully",
             data=cache_data
         )
     
     stmt = select(Doctor).options(
          joinedload(Doctor.department),
          selectinload(Doctor.availabilities)
     ).where(Doctor.id == doctor_id)

     doctor = db.scalars(stmt).first()

     if doctor is None:
          raise DoctorNotFound()
     
     doctor_data = SingleDoctor.model_validate(doctor).model_dump(mode="json")
     set_cached_data(redis_key, doctor_data, REDIS_EXP)
     response.headers["X-Cache"] = "MISS"
     return SuccessResponse(
         message="Doctor fetched successfully",
         data=doctor
     )
     
@router.get("/",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))],
            response_model=SuccessResponse[list[DoctorOut]]
            )
def get_all_doctors(response: Response,
    db: Annotated[Session, Depends(get_db)],
                    q: pagination_deps):
     
     redis_key = f"doctor:lists:page:{q.page}:limit:{q.limit}"
     cache_data = get_cached_data(redis_key)

     if cache_data is not None:
         response.headers["X-Cache"] = "HIT"
         return SuccessResponse(
             message="Doctor fetched successfully",
             data=cache_data
         )
     
     stmt = select(Doctor).options(
          joinedload(Doctor.department),
          selectinload(Doctor.availabilities)
     ).where(
         Doctor.is_active == True
         ).order_by(Doctor.created_at).offset(q.skip).limit(q.limit)

     doctors = db.scalars(stmt).unique().all()
     doctor_data = [
    DoctorOut.model_validate(doctor).model_dump(mode="json")
    for doctor in doctors
]
     set_cached_data(redis_key, doctor_data, REDIS_EXP)
     response.headers["X-Cache"] = "MISS"
     return SuccessResponse(
         message="Doctor fetched successfully",
         data=doctors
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
    
@router.put("/{doctor_id}", dependencies=[Depends(require_role(RoleName.Admin))])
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

        if update_data is not None:
            exit_doctor = doctor_exits(db, phone=updated_phone)
            if exit_doctor is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="doctor already exit with phone number"
                )

        if update_data is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one field is required for update"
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
    return {"success": True, "message":"doctor update successfully"}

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

@router.get("/{doctor_id}/availability")
def get_doctor_availability(doctor_id: int, db: Annotated[Session, Depends(get_db)]):
    pass
    

    
