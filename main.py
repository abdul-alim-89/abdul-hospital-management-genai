import time
import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError

# from routers import doctors, patients, system, users, auth, health
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from api.health import router as health_router
from api.v1.router import v1_router
from core.app_exception_handler import app_exception_handler
from core.config import settings
from core.exception_handlers import http_exception_handler
from core.exceptions import AppException
from core.logging_config import get_logger, setup_logging

# from core.metrics import REQUEST_COUNT, REQUEST_LATENCY, HTTP_REQUESTS_IN_PROGRESS
from core.metrics import instrumentator
from core.rate_limiter import limiter
from core.sentry_config import init_sentry
from core.validation_handlers import validation_exception_handler
from schemas.response import ErrorDetail, ErrorResponse
from ai_assistant.api.chat import router as chat_router
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s %(levelname)s %(name)s %(message)s",
# )

# logger = logging.getLogger("hospital.api")

setup_logging(settings.LOG_LEVEL)

init_sentry()

logger = get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "application_started",
        service="hospital-api",
        environment="development"

    )

    yield

    logger.info(
        "application_stoped",
        service="hospital-api"
    )


app = FastAPI(lifespan=lifespan, 
              title="City Hospital",
              description="Hospital Management System REST APIs",
              version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allow_origins,
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'DELETE', 'PUT', 'PATCH'],
    allow_headers=['Authorization', 'Content-Type']

)
@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)

    request_id = str(uuid.uuid4())
    start_time = time.perf_counter()
    status_code = 500

    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id)
    request.state.request_id = request_id

    logger.info("request_started", method=request.method, path=request.url.path)

    try:
        response = await call_next(request)
        status_code = response.status_code
    except Exception:
        logger.exception(
            "request_failed",
            method=request.method,
            path=request.url.path,
        )
        error_body = ErrorResponse(
            message="Internal server error",
            error=ErrorDetail(code="HTTP_500", details=None),
        )
        response = JSONResponse(
            status_code=500,
            content=error_body.model_dump(mode="json"),
        )

    duration_ms = (time.perf_counter() - start_time) * 1000

    # headers success aur error dono response par lagenge
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )

    route = request.scope.get("route")
    endpoint = route.path if route is not None else "unmatched"

    logger.info(
        "request_finished",
        method=request.method,
        endpoint=endpoint,
        status_code=status_code,
        duration_ms=round(duration_ms, 2),
    )

    structlog.contextvars.clear_contextvars()
    return response

instrumentator.instrument(app)

instrumentator.expose(
    app,
    endpoint="/metrics",
    include_in_schema=False,
)

app.state.limiter = limiter
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.get("/")
def welcome():
    return {"message": "Welcome to City Hospital"}

# @app.get("/demo")
# def demo():
#     REQUEST_COUNT.labels(
#         method="GET",
#         endpoint="/demo",
#         status_code="200",
#     ).inc()

#     with REQUEST_LATENCY.labels(
#         method="GET",
#         endpoint="/demo",
#     ).time():
#         return {"message": "Metrics working"}
    
app.include_router(health_router)
app.include_router(v1_router)
app.include_router(
    chat_router,
    prefix="/api/v1",
)

