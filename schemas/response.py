from typing import Generic, Literal, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    success: Literal[True] = True
    message: str
    data: T

class ErrorDetail(BaseModel):
    code: str
    details: str | None = None

class ErrorResponse(BaseModel):
    success: Literal[False] = False
    message: str
    error: ErrorDetail