from typing import Annotated

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from core.deps import get_current_user, require_role
from core.security import (
    hash_password,
)
from core.exceptions import UserNotFound
from db.database import get_db
from models.roles import Role
from models.users import User
from schemas.roles import RoleName
from schemas.users import CreateUser, GetUser
from email_templates import user_email_templates
from tasks.emails import send_admin_new_user_notification, send_welcome_user_email

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Users"])

def user_exits(user_email: str, db: Session):
    exit_user = db.scalars(select(User).where(User.email == user_email)).first()
    #print(exit_user)
    if exit_user is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail="User with this email already exists")
    return True

def role_exits(role_id: int, db: Session):
    role = db.get(Role, role_id)

    if role is not None:
        return True
    
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail="role not found")


@router.get("/", dependencies=[Depends(require_role(RoleName.Admin))], response_model=list[GetUser])
def get_users(db: Annotated[Session, Depends(get_db)]):
    smt = select(User).order_by(User.created_at)
    users = db.scalars(smt).fetchall()
    return users

@router.get("/me", response_model=GetUser)
def read_user_me(current_user: str = Depends(get_current_user)):
    return current_user

@router.get("/{user_id}", response_model=GetUser)
def get_single_user(user_id: int,
                    db: Annotated[Session, Depends(get_db)],
                    current_user: Annotated[User, Depends(get_current_user)]):

    if current_user.role.name != RoleName.Admin and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied"
        )
    user = db.scalars(select(User).where(User.id == user_id)).first()

    if user is None:
        raise UserNotFound()
    
    return user


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_user(user: CreateUser, 
                db: Annotated[Session, Depends(get_db)],
                background: BackgroundTasks
                ):
    logger.info("user_creation_started")
    user_exits(user.email, db)
    role_exits(user.role_id, db)

    passwor_hash = hash_password(user.password)

    user = User(email=user.email, 
                password=passwor_hash, 
                role_id=user.role_id,
                is_active= user.is_active
                )
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info("user_creation_success")
    except SQLAlchemyError:
        db.rollback()
        logger.exception(
            "user_creation_failed"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while creating the user"
        )
    subject, body = user_email_templates.get_admin_notification_template("User", user.email)

    user_subject, user_body = user_email_templates.get_welcome_email_template(user.email)

    send_welcome_user_email.delay(user.email, user_subject, user_body, True)
    send_admin_new_user_notification.delay("aalim@deqode.com", subject, body)
    # background.add_task(email_service.send_admin_email,
    #                     "aalim@deqode.com",
    #                     subject,
    #                     body)
    # background.add_task(email_service.send_user_email, 
    #                     user.email, 
    #                     user_subject, 
    #                     user_body, 
    #                     True)
    return {
        "success": True,
        "message": "User created successfully",
        "user_id": user.id
    }

@router.patch("/{user_id}")
def update_user(current_user: Annotated[User, Depends(require_role(RoleName.Admin))]):
    pass

@router.delete("/{user_id}", dependencies=[Depends(require_role(RoleName.Admin))])
def delete_user():
    pass







