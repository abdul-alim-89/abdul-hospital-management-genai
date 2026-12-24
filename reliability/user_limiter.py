
import logging

from fastapi import HTTPException, status
from redis.exceptions import RedisError

from core.redis_service import redis_client

logger = logging.getLogger(__name__)


USER_RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])

if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end

local ttl = redis.call('TTL', KEYS[1])

return {count, ttl}
"""


def check_user_rate_limit(
    user_id: str,
    limit: int = 10,
    window_seconds: int = 60,
) -> None:

    key = f"ai:user:{user_id}"

    try:
        result = redis_client.eval(
            USER_RATE_LIMIT_SCRIPT,
            1,
            key,
            window_seconds,
        )

        count, ttl = int(result[0]), int(result[1])

    except RedisError:
        logger.exception(
            "User rate limiter Redis operation failed"
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Request protection service unavailable",
        )

    if count > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="User request limit exceeded.",
            headers={"Retry-After": str(max(ttl, 1))},
        )
