from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from core.deps import oauth2_scheme
from core.exceptions import UserNotFound
from core.rate_limiter import limiter
from core.redis_service import delete_redis_data, get_redis_data, set_redis_data
from core.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
    verify_refresh_token,
    verify_token,
)
from db.database import get_db
from models.users import User

router = APIRouter(tags=["Auth"])

@router.post("/login")
@limiter.limit("5/minute")
def login(request: Request,
          response: Response,
          form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
          db: Annotated[Session, Depends(get_db)]):
    email = form_data.username.strip()
    password = form_data.password

    user = db.scalars(select(User).options(joinedload(User.role)).where(
        User.email == email
    )).first()

    if user is None:
        raise UserNotFound()
    
    is_correct_pswd = verify_password(password, user.password)

    if not is_correct_pswd:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password. Please try again later"
        )
    role_name = user.role.name if user.role else "user"

    if role_name:
        token = create_access_token(userid=user.id, role=role_name)
        refresh_token = create_refresh_token(userid=user.id, role=role_name)
        return {"access_token": token, "refresh_token": refresh_token, "token_type": "bearer"}

@router.post("/refresh-token")
@limiter.limit("5/minute")
def verify_refresh_token_endpoint(x_refresh_token: Annotated[str, Header(...)],
                                  request: Request):

    payload = verify_refresh_token(x_refresh_token)

    userid = payload.get("sub")
    jti = payload.get("jti")
    role_name = payload.get("role")

    redis_key = f"refresh:{userid}"

    redis_jti = get_redis_data(key=redis_key)

    invalide_refresh_exception = HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is invalid"
            )

    if jti is None or redis_jti is None:
        raise invalide_refresh_exception
    
    if jti != redis_jti:
        raise invalide_refresh_exception

    new_access_token = create_access_token(userid=userid, role=role_name)
    new_refresh_token = create_refresh_token(userid=userid, role=role_name)

    return {"access_token": new_access_token, "refresh_token": new_refresh_token, "token_type": "bearer"}

@router.post("/logout")
def logout(token: Annotated[str, Depends(oauth2_scheme)],
           x_refresh_token: Annotated[str, Header(...)]):
    
    payload_token = verify_token(token)
    payload_refresh_token = verify_refresh_token(x_refresh_token)

    access_jti = payload_token.get("jti")
    access_userid = payload_token.get("sub")
    access_exp = payload_token.get("exp")

    if access_jti and access_exp:
        current_time = datetime().timestamp()

        remaining_time = int(access_exp - current_time)

        if remaining_time > 0:
            access_redis_key = f"access:{access_userid}"
            set_redis_data(access_redis_key, 1, remaining_time)
    if payload_refresh_token:
        refresh_userid = payload_refresh_token.get("sub")
        refresh_redis_key = f"refresh:{refresh_userid}"
        delete_redis_data(refresh_redis_key)

    return {"success": True, "message":"Logged out successfully"}



    
    