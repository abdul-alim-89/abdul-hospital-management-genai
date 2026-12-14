from typing import Annotated
from datetime import timezone,datetime
from fastapi import APIRouter, Depends, HTTPException, status, Header, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select
from db.database import get_db
from models.users import User
from core.security import verify_password, create_access_token, create_refresh_token, verify_refresh_token, verify_token
from core.redis_service import get_redis_data, set_redis_data, delete_redis_data
from core.deps import oauth2_scheme, get_current_user
from core.rate_limiter import limiter
from schemas.response import SuccessResponse
from core.logging_config import get_logger

logger = get_logger(__name__)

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
        logger.warning("login_failed", reason="invalid_credentials")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    is_correct_pswd = verify_password(password, user.password)

    if not is_correct_pswd:
        logger.warning("login_failed", reason="invalid_credentials")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
            )

    if not user.role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User role not assigned"
            )
    
    role_name = user.role.name

    if role_name:
        token = create_access_token(userid=user.id, role=role_name)
        refresh_token = create_refresh_token(userid=user.id, role=role_name)
        
        logger.info("login_successfully", user_id=user.id, role=role_name)
        return {"access_token": token, "refresh_token": refresh_token, "token_type": "bearer"}

@router.post("/refresh-token")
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

    if jti is None or redis_jti is None or jti != redis_jti:
        logger.warning("refresh_token_rejected", reason="invalid_refresh_token")
        raise invalide_refresh_exception

    delete_redis_data(redis_key)

    new_access_token = create_access_token(userid=userid, role=role_name)
    new_refresh_token = create_refresh_token(userid=userid, role=role_name)

    logger.info("new_access_token_created", user_id=userid)
    return {"access_token": new_access_token, "refresh_token": new_refresh_token, "token_type": "bearer"}

@router.post("/logout")
def logout(token: Annotated[str, Depends(oauth2_scheme)],
           x_refresh_token: Annotated[str, Header(...)],
           current_user: Annotated[User, Depends(get_current_user)]):
    
   
    payload_token = verify_token(token)
    payload_refresh_token = verify_refresh_token(x_refresh_token)

    access_jti = payload_token.get("jti")
    access_userid = payload_token.get("sub")
    access_exp = payload_token.get("exp")
    refresh_userid = payload_refresh_token.get("sub")


    if access_userid != str(current_user.id) or refresh_userid != str(current_user.id):
        logger.warning("logout_permission_denied", eason="token_user_mismatch",user_id=current_user.id)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied"
        )
    
    refresh_jti = payload_refresh_token.get("jti")
    refresh_redis_key = f"refresh:{refresh_userid}"
    stored_jti = get_redis_data(key=refresh_redis_key)
        
    if not refresh_jti or stored_jti != refresh_jti:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or revoked refresh token"
                )
   
    
    if access_jti and access_exp:
        remaining_time = int(access_exp - datetime.now(timezone.utc).timestamp())
        
        if remaining_time > 0:
            access_redis_key = f"access:{access_jti}"
            set_redis_data(access_redis_key, 1, remaining_time)
            
        
    delete_redis_data(refresh_redis_key)

    logger.info("logout_successfully", user_id=access_userid)
    return SuccessResponse(
        message="Logged out successfully",
        data=[]
    )



    
    