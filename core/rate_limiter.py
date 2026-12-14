
import logging

from slowapi import Limiter
from slowapi.util import get_remote_address

from core.config import settings

redis_url = f"redis://{settings.redis_host}:{settings.redis_port}"

logger = logging.getLogger(__name__)

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=redis_url,  
    strategy="fixed-window",
    default_limits=["5/minute"],
    headers_enabled=True,      
)

# FIXED_WINDOW_SCRIPT = """
# local count = redis.call('INCR', KEYS[1])

# if count == 1 then
#     redis.call('EXPIRE', KEYS[1], ARGV[1])
# end

# local ttl = redis.call('TTL', KEYS[1])

# return {count, ttl}
# """


# def check_rate_limit(
#     key: str,
#     limit: int = 5,
#     window_seconds: int = 60,
# ) -> None:
#     try:
#         result = redis_client.eval(
#             FIXED_WINDOW_SCRIPT,
#             1,
#             key,
#             window_seconds,
#         )
#     except RedisError:
#         logger.exception("Rate limiter Redis operation failed")
#         raise HTTPException(
#             status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
#             detail="Request protection service unavailable",
#         )

#     count, ttl = int(result[0]), int(result[1])

#     if count > limit:
#         raise HTTPException(
#             status_code=status.HTTP_429_TOO_MANY_REQUESTS,
#             detail="Too many requests. Try again later.",
#             headers={"Retry-After": str(max(ttl, 1))},
#         )
