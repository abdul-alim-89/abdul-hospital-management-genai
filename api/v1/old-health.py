from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
import structlog
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from db.database import SessionLocal
from core.redis_service import redis_client
from redis.exceptions import RedisError

logger = structlog.getLogger(__name__)

router = APIRouter(tags=["System"])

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
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        checks["database"] = "up"

    except SQLAlchemyError as err:
        checks["database"] = "down"
        logger.exception(f"readiness_database_failed")

    finally:
        db.close()

    try:
        redis_client.ping()
        checks["redis"] = "up"

    except RedisError as err:
        checks["redis"] = "down"
        logger.exception(f"readiness_redis_failed {err}")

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

  
        
