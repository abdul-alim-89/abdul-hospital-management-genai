
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from core.redis_service import get_cached_data, set_cached_data
from models.wards import Wards
from schemas.common import CacheTTL
from schemas.wards import WardOut, WardType


def get_all_wards(db: Session, ward_type: WardType | None = None):
    try:
       redis_key = f"wards:all:{ward_type}"
       print(redis_key)

       cache_wards = get_cached_data(redis_key)

       if cache_wards is not None:
           return cache_wards, "HIT"

       stmt = select(Wards).where(Wards.is_active == True)

       if ward_type is not None:
           stmt = stmt.where(Wards.ward_type == ward_type)
       
       wards = db.scalars(stmt).all()
       wards_data = [WardOut.model_validate(w).model_dump(mode="json") for w in wards]
       set_cached_data(redis_key, wards_data, exp=int(CacheTTL.HOUR_1))

       return wards_data, "MISS"

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while creating payment"
        )

    except Exception:
        db.rollback()
        raise    
