import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, status

# from pwdlib import PasswordHash
from passlib.context import CryptContext

from core.config import settings
from core.logging_config import get_logger
from core.redis_service import get_redis_data, set_redis_data

logger = get_logger(__name__)

SECRET_KEY = settings.secret_key.get_secret_value()
ALGORITHM = settings.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes
REFRESH_TOKEN_SECRET = settings.refresh_token_secret.get_secret_value()
REFRESH_TOKEN_EXPIRE_DAY = settings.refresh_token_expire_day

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)


# password_hasher = PasswordHash.recommended()

# def hash_password(password: str) -> str:
#     return password_hasher.hash(password)

# def verify_password(password: str, hash_password: str) -> bool:
#     return password_hasher.verify(password, hash_password)

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(pswd: str, hash_pswd: str) -> bool:
    return pwd_context.verify(pswd, hash_pswd)

def create_access_token(userid: int, role: str) -> str:

    now = datetime.now(timezone.utc)
    key = uuid.uuid4()

    payload = {
        "sub": str(userid),
        "role": role,
        "type": "access",
        "jti": str(key),
        "issuer": "hospital",
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    }
    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )
    logger.info("access_token_created", user_id=userid, role=role)
    return token

def verify_token(token: str):
    try:
        token = token.strip()

        if token.lower().startswith("bearer "):
            token = token[7:].strip()

        if len(token.split(".")) != 3:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Malformed access token",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        jti = payload.get("jti")
        if jti:
            redis_key = f"access:{jti}"

            if get_redis_data(redis_key):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token has been revoked. Please login again",
                    headers={"WWW-Authenticate": "Bearer"}
                )
            
            return payload
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been expired.",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    except jwt.PyJWTError:
        logger.exception("invalid_access_token")
        raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Could not validate credentials",
                    headers={"WWW-Authenticate": "Bearer"}
                )

def create_refresh_token(userid: int, role: str) -> str:

    # redis_key = f"refresh:{userid}"
    # delete_redis_data(redis_key)

    now = datetime.now(timezone.utc)
    random_key = str(uuid.uuid4())

    payload = {
        "sub": str(userid),
        "role": role,
        "type": "refresh",
        "jti": random_key,
        "issuer": "hospital",
        "iat": now,
        "exp": now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAY)
    }
    token = jwt.encode(
        payload,
        REFRESH_TOKEN_SECRET,
        algorithm=ALGORITHM
    )
    
    exp = int(timedelta(days=REFRESH_TOKEN_EXPIRE_DAY).total_seconds())
    redis_key = f"refresh:{userid}"
    set_redis_data(redis_key, random_key, exp=exp)
    logger.info("refresh_token_created", user_id=userid, role=role)
    return token

def verify_refresh_token(token: str):
    # print("Token type:", type(token))
    # print("Token parts:", len(token.split(".")))
    # print("Bearer prefix:", token.startswith("Bearer "))
    try:
        payload = jwt.decode(
            token,
            REFRESH_TOKEN_SECRET,
            algorithms=[ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been expired.",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except jwt.PyJWTError:
        logger.exception("invalid_refresh_token")
        raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Could not validate credentials",
                    headers={"WWW-Authenticate": "Bearer"}
                )