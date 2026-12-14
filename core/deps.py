from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from core.security import verify_token
from db.database import get_db
from models.users import User
from schemas.roles import RoleName

# from core.rate_limiter import check_rate_limit

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def get_current_user(token: Annotated[str, Depends(oauth2_scheme)],
                     db: Annotated[Session, Depends(get_db)]):
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if token is None:
        raise credentials_exception
    
    payload = verify_token(token)
    #print(payload)
    #return payload
    sub = payload.get("sub")
    if sub is None:
        raise credentials_exception
    
    userid = int(sub)
    user = db.scalars(select(User).options(joinedload(User.role)).where(
        User.id == userid,
        User.is_active == True)).first()
    #print(user)

    if user is None:
        raise credentials_exception

    return user

def require_role(*allowed_role: RoleName):

    def check_user(user: Annotated[User, Depends(get_current_user)]):

        if user.role.name not in allowed_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access permission deneid"
            )
        return user
    
    return check_user

class CheckApiKey:

    def __init__(self, x_api_key: Annotated[str, Header(...)]):
        if x_api_key != "admin123@@":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorize access"
            )
        self.apikey = x_api_key

class Pagination:

    def __init__(self,
                 page: Annotated[int, Query(ge=1)] = 1, 
                 limit: Annotated[int, Query(ge=1, le=100)] = 10):
        self.page = page
        self.limit = limit
        self.skip = (page - 1) * limit

pagination_deps = Annotated[Pagination, Depends(Pagination)]

# def limit_login_requests(request: Request):
#     client_ip = request.client.host if request.client else "unknown"

#     check_rate_limit(
#         key=f"rate_limit:login:{client_ip}",
#         limit=5,
#         window_seconds=60,
#     )