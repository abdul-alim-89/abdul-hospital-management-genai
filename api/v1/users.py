from typing import Annotated
import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from db.database import get_db
from models.users import User
from models.roles import Role
from schemas.users import CreateUser, UpdateUser, GetUser
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from core.deps import get_current_user, require_role
from core.security import hash_password
from schemas.roles import RoleName
from email_templates import user_email_templates
from tasks.emails import send_admin_new_user_notification, send_welcome_user_email
from services.common import exit_data
from core.exceptions import NotFoundError
from schemas.response import SuccessResponse
from core.config import settings

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Users"])

def user_email_exits(user_email: str, db: Session):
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


@router.get("/", 
            dependencies=[Depends(require_role(RoleName.Admin))], 
            response_model=SuccessResponse[list[GetUser]])
def get_all_users(db: Annotated[Session, Depends(get_db)]):
    smt = select(User).order_by(User.created_at)
    users = db.scalars(smt).fetchall()
    return SuccessResponse(
        message="Users fetch successfully",
        data=users
    )

@router.post("/", 
             status_code=status.HTTP_201_CREATED, 
             dependencies=[Depends(require_role(RoleName.Admin))],
             response_model=SuccessResponse[GetUser])
def create_user(user: CreateUser, 
                db: Annotated[Session, Depends(get_db)],
                ):
    
    logger.info("user_creation_started")
    user_email_exits(user.email, db)
    role_exits(user.role_id, db)

    passwor_hash = hash_password(user.password)

    user = User(email=user.email,
                first_name=user.first_name,
                last_name=user.last_name,
                phone_number=user.phone_number,
                password=passwor_hash, 
                role_id=user.role_id,
                is_active= user.is_active
                )
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info("user_created_successfully", user_id=user.id)
    except SQLAlchemyError:
        db.rollback()
        logger.exception("user_creation_failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while creating the user"
        )
    user_name = f"{user.first_name} {user.last_name}"
    subject, body = user_email_templates.get_admin_notification_template("User", user.email)

    user_subject, user_body = user_email_templates.get_welcome_email_template(user_name)


    send_welcome_user_email.delay(user.email, user_subject, user_body, True)
    send_admin_new_user_notification.delay(settings.admin_email_notification, subject, body)
    # background.add_task(email_service.send_admin_email,
    #                     "aalim@deqode.com",
    #                     subject,
    #                     body)
    # background.add_task(email_service.send_user_email, 
    #                     user.email, 
    #                     user_subject, 
    #                     user_body, 
    #                     True)
    return SuccessResponse(
        message="User created successfully",
        data=user
    )

@router.get("/me", response_model=SuccessResponse[GetUser])
def read_user_me(current_user: str = Depends(get_current_user)):
    user = current_user
    return SuccessResponse(
        message="User fetch successfully",
        data=user
    )

@router.get("/{user_id}", response_model=SuccessResponse[GetUser])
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
        raise NotFoundError(msg="User not found")

    # if user is None:
    #     raise HTTPException(
    #         status_code=status.HTTP_404_NOT_FOUND,
    #         detail="User not found"
    #     )
    return SuccessResponse(
        message="User fetch successfully",
        data=user
    )




@router.patch("/{user_id}")
def update_user(user_id: int,
                updated_user:SuccessResponse[UpdateUser],
                current_user: Annotated[User, Depends(get_current_user)],
                db: Annotated[Session, Depends(get_db)]):
    try:
        #return current_user
        if current_user.id != user_id and current_user.role.name != RoleName.Admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied"
            )

        user = exit_data(db, User, id=user_id)

        updated_data = updated_user.model_dump(exclude_unset=True, exclude_none=True)

        for key, val in updated_data.items():
            setattr(user, key, val)

        db.commit()
        db.refresh(user)

        return SuccessResponse(
            message="User updated successfully",
            data=user
        )
        
    except IntegrityError:
           db.rollback()
           raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot update this user record. This is conflict"
                )
    except SQLAlchemyError:
           db.rollback()
           raise HTTPException(
                          status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="An error occurred while updating the user")

@router.delete("/{user_id}", 
               status_code=status.HTTP_204_NO_CONTENT,
               dependencies=[Depends(require_role(RoleName.Admin))])
def delete_user():
    pass

@router.patch("/{user_id}/status",
              dependencies=[Depends(require_role(RoleName.Admin))])
def update_user_status():
    pass







