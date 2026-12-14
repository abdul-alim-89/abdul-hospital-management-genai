from typing import Annotated
import structlog
from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from db.database import get_db
from schemas.wards import WardOut
from schemas.response import SuccessResponse
from services.wards_service import get_all_wards
from core.deps import require_role
from schemas.roles import RoleName
from schemas.wards import WardType

router = APIRouter(tags=["Wards"])

@router.get("/", 
            response_model=SuccessResponse[list[WardOut]],
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def all_wards(db: Annotated[Session, Depends(get_db)],
              response: Response,
              ward_type: WardType = None):
    wards, cache_status = get_all_wards(db=db, ward_type=ward_type)
    response.headers["X-Cache"] = cache_status

    return SuccessResponse(
        message="Ward fetch successfully",
        data=wards
    )


@router.post("/", 
             status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(RoleName.Admin))])
def create_ward():
    pass

@router.get("/{ward_id}",
            dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def single_ward():
    pass

@router.patch("/{ward_id}/status",
              dependencies=[Depends(require_role(RoleName.Admin))])
def change_ward_status():
    pass

@router.patch("/{ward_id}/daily-charge",
              dependencies=[Depends(require_role(RoleName.Admin))])
def update_ward_charge():
    pass

@router.put("/{ward_id}",
            dependencies=[Depends(require_role(RoleName.Admin))])
def update_full_ward():
    pass



