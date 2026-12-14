from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class WardType(str, Enum):
    
    GENERAL = "general"
    ICU = "icu"
    PRIVATE = "private"

class CreateWard(BaseModel):
    ward_name: str = Field(min_length=2)
    ward_type: WardType
    daily_charge: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    total_beds: int = Field(ge=1)
    is_active: bool = Field(default=False)

class WardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ward_name: str
    ward_type: str
    daily_charge: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    total_beds: int
    available_beds: int
    is_active: bool