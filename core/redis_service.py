import json
import logging

import redis
from fastapi import HTTPException, status
from redis.exceptions import RedisError

from core.config import settings

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

redis_host = settings.redis_host
redis_port = settings.redis_port

#print(f"Connecting to Redis at {redis_host}:{redis_port}")
redis_client = redis.Redis(
    host=redis_host,
    port=redis_port,
    db=0,
    decode_responses=True,
    max_connections=20,
    socket_timeout=5.0,
    socket_connect_timeout=5.0
)

def get_redis():
    return redis_client

def set_redis_data(key: str, value: str, exp: int | None = None):

    try:
        if exp is not None:
            redis_client.set(key, value, ex=exp)
        else:
            redis_client.set(key, value)
    except RedisError:
        logger.exception("Redis set error")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cache service is unavailable"
        )



def get_redis_data(key: str):

    try:

        return redis_client.get(key)
    except RedisError:
        logger.exception("Redis get error")
        raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Cache service is unavailable"
            )
        
def delete_redis_data(key: str):

    try:
        redis_client.delete(key)
    except RedisError:
            logger.exception("Redis delete error")
            raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Cache service is unavailable"
                )

def set_cached_data(key: str, data, exp:int | None = None):
    try:
        value = json.dumps(data)
        if exp is not None:
            redis_client.set(key, value, ex=exp)
        else:
            redis_client.set(key, value)
    except RedisError:
        logger.exception("Redis error on set data")
        return

def get_cached_data(key: str):
    try:
        cached = redis_client.get(key)

        if cached:
            return json.loads(cached)
        
        return None
    
    except RedisError:
        logger.exception("Redis error on get data")
        return None

def delete_cached_data(key: str):
    try:

        redis_client.delete(key)
        return True
    except RedisError:
        logger.exception("Redis error on delete data")
        return False

def delete_cache_pattern(pattern: str) -> int:
    deleted_count = 0
    batch = []

    for key in redis_client.scan_iter(
        match=pattern,
        count=100,
    ):
        batch.append(key)

        if len(batch) >= 100:
            deleted_count += redis_client.delete(*batch)
            batch.clear()

    if batch:
        deleted_count += redis_client.delete(*batch)

    return deleted_count