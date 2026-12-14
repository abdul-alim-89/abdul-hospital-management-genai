from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from core.exceptions import DoctorNotFound
from core.redis_service import get_cached_data, set_cached_data
from models.doctors import Availability, Doctor
from schemas.common import CacheTTL
from schemas.doctors import DoctorOut, SingleDoctor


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

def get_filtered_doctors(db: Session, filter):
    redis_key = f"doctor:lists:{filter.q}:{filter.availability}:{filter.min_price}:{filter.max_price}:{filter.page}:{filter.limit}"


    cache_data = get_cached_data(redis_key)

 
    if cache_data is not None:
        return cache_data, "HIT"
    
    stmt = select(Doctor).where(Doctor.is_active == True).options(
        joinedload(Doctor.department),
        selectinload(Doctor.availabilities)
    )

    skip = (filter.page - 1) * filter.limit

    if filter.q is not None:
        q = filter.q.lower().strip()
        stmt = stmt.where(or_(
            Doctor.first_name.ilike(f"%{q}%"),
            Doctor.last_name.ilike(f"%{q}%")
        ))

    if (filter.min_price is not None 
        and filter.max_price is not None 
        and filter.min_price > filter.max_price):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Min price should not be greather than max price"
            )

    if filter.min_price is not None:
        stmt = stmt.where(Doctor.fees >= filter.min_price)

    if filter.max_price is not None:
        stmt = stmt.where(Doctor.fees <= filter.max_price)

    if filter.availability is not None:
        stmt = stmt.where(Doctor.availabilities.any(Availability.day == filter.availability))
    
    stmt = stmt.order_by(Doctor.created_at.desc(), Doctor.id.desc()).limit(filter.limit).offset(skip)
    result = db.scalars(stmt).unique().all()
    doctors_data = [DoctorOut.model_validate(item).model_dump(mode="json") for item in result]
    set_cached_data(redis_key, doctors_data, int(CacheTTL.MIN_30))
    return doctors_data, "MISS"

def get_doctor_by_id(db: Session, doctor_id: int):
     redis_key = f"doctor:{doctor_id}"

     cache_data = get_cached_data(redis_key)

     if cache_data is not None:

         return cache_data, "HIT"
     
     stmt = select(Doctor).options(
          joinedload(Doctor.department),
          selectinload(Doctor.availabilities)
     ).where(Doctor.id == doctor_id)

     doctor = db.scalars(stmt).first()

     if doctor is None:
          raise DoctorNotFound()
     
     doctor_data = SingleDoctor.model_validate(doctor).model_dump(mode="json")
     set_cached_data(redis_key, doctor_data, CacheTTL.MIN_15)

     return doctor_data, "MISS"