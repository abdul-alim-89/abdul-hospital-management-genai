from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from core.deps import require_role
from schemas.roles import RoleName


router = APIRouter(tags=["Departments"])

@router.get("/", dependencies=[Depends(require_role(RoleName.Admin, RoleName.Receptionist))])
def all_departments():
    pass

@router.post("/", 
             status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(RoleName.Admin))])
def create_department():
    pass

@router.delete("/", dependencies=[Depends(require_role(RoleName.Admin))])
def delete_department():
    pass

@router.get("/{department_id}", dependencies=[Depends(require_role(RoleName.Admin))])
def single_departments():
    pass

@router.put("/{departments_id}", dependencies=[Depends(require_role(RoleName.Admin))])
def update_departments():
    pass



