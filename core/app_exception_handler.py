from fastapi import Request
from fastapi.responses import JSONResponse

from core.exceptions import AppException
from schemas.response import ErrorDetail, ErrorResponse


def app_exception_handler(reqest: Request, exc: AppException):

    response = ErrorResponse(
        message=exc.message,
        error=ErrorDetail(
            code=exc.error_code,
            details=exc.details
        )
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump(mode="json")
    )
