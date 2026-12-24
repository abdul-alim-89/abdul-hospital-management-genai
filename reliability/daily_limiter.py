
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from redis.exceptions import RedisError

from core.redis_service import redis_client

logger = logging.getLogger(__name__)


DAILY_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])

if count == 1 then
    redis.call('EXPIREAT', KEYS[1], ARGV[1])
end

return count
"""


def check_daily_limit(
    user_id: str,
    limit: int = 100,
) -> None:

    now = datetime.now(ZoneInfo("Asia/Kolkata"))

    key = f"ai:daily:{user_id}:{now.date()}"

    tomorrow = now.replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    from datetime import timedelta
    tomorrow += timedelta(days=1)

    expiry_timestamp = int(tomorrow.timestamp())

    try:
        count = redis_client.eval(
            DAILY_LIMIT_SCRIPT,
            1,
            key,
            expiry_timestamp
        )

    except RedisError:
        logger.exception("Daily limiter Redis error")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Request protection service unavailable"
        )

    if int(count) > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Daily AI usage limit reached."
        )
