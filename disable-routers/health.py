import structlog
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from core.redis_service import redis_client
from db.database import get_db

logger = structlog.getLogger(__name__)

router = APIRouter(tags=["Health"])

@router.get("/health")
def health_check():
    return {"status": "alive"}


@router.get("/ready")
def ready():
    #print(dir(redis_client))
    checks = {
        "database": "unknown",
        "redis": "unknown"
    }

    try:
        db = get_db()
        db.execute(text("SELECT 1"))
        checks["database"] = "up"

    except SQLAlchemyError:
        checks["database"] = "down"
        logger.exception("readiness_database_failed")

    try:
        redis_client.ping()
        checks["redis"] = "up"

    except RedisError:
        checks["redis"] = "down"
        logger.exception("readiness_redis_failed")

    ready = all(value == "up" for value in checks.values())

    return JSONResponse(
        status_code=(
            status.HTTP_200_OK
            if ready
            else status.HTTP_503_SERVICE_UNAVAILABLE
        ),
        content={
            "status": "ready" if ready else "not_ready",
            "checks": checks,
        },
    )

  
        
