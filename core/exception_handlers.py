from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from schemas.response import ErrorDetail, ErrorResponse


def http_exception_handler(request: Request, exc: HTTPException):
    
    message = (exc.detail if isinstance(exc.detail, str) else "request failed")

    response = ErrorResponse(
        message=message,
        error=ErrorDetail(
            code=f"HTTP_{exc.status_code}",
            details= (exc.detail if isinstance(exc.detail, str) else None)
        )
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump(mode="json"),
        headers=exc.headers
    )

    
