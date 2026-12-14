from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from db.database import get_db

router = APIRouter(tags=["System"])

@router.get("/")
def welcome():
    return {"message": "Welcome to City Hospital"}

@router.get("/db-check")
def db_check(db : Annotated[Session, Depends(get_db)]):
    try:
        db.execute(text("SELECT 1"))
        return {"success": True, "message": "db connected successfully"}
    except SQLAlchemyError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="database connection failed")

# @router.get("/test")
# def check_dep(api_key = Depends(CheckApiKey)):
#     return api_key

# @router.get("/health")
# def health_check():
#     return {"status": "healthy"}