from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict
)


class ServiceBase(BaseModel):
    service_name: str = Field(
        min_length=2,
        max_length=150
    )

    category_id: int = Field(gt=0)

    price: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )


class ServiceCreate(ServiceBase):
    pass


class ServiceUpdate(BaseModel):
    service_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150
    )

    category_id: int | None = Field(
        default=None,
        gt=0
    )

    price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=10,
        decimal_places=2
    )


class ServiceStatusUpdate(BaseModel):
    is_active: bool


class ServiceChargeUpdate(BaseModel):
    price: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )


class ServiceOut(ServiceBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class ServiceListOut(BaseModel):
    total: int
    page: int
    limit: int
    services: list[ServiceOut]