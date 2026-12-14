from datetime import time
from decimal import Decimal
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Day = Literal[
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]

class DepartmentName(str, Enum):
     Cardiology = "cardiology"
     Neurology  = "neurology"
     Orthopedics = "orthopedics"

class Availbiliy(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    day: Day
    start_time: time
    end_time: time

class UpdateAvailbiliy(BaseModel):
    id: int | None = Field(gt=0, default=None)
    day: Day
    start_time:time
    end_time: time

class CreateDoctor(BaseModel):
    model_config = ConfigDict(extra='forbid')
    first_name : str
    last_name: str
    email: EmailStr
    phone: str = Field(min_length=10, pattern=r"^[0-9]{10}$")
    specialization: str | None = None
    department_id: int
    experience: float = Field(ge=0, default=0)
    availbilty: list[Availbiliy] | None = None
    fees: Decimal = Field(gt=0, max_digits=10, decimal_places=2)

class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    description: str
    name: str

class SingleDoctor(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name : str
    last_name: str
    email: EmailStr
    phone: str = Field(min_length=10, pattern=r"^[0-9]{10}$")
    specialization: str | None = None
    department: DepartmentOut
    experience: float = Field(ge=0)
    availabilities: list[Availbiliy]
    fees: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    

class DoctorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name : str
    last_name: str
    email: EmailStr
    phone: str = Field(min_length=10, pattern=r"^[0-9]{10}$")
    specialization: str | None = None
    experience: float = Field(ge=0)
    availabilities: list[Availbiliy]
    fees: Decimal = Field(gt=0, max_digits=10, decimal_places=2)


class UpdateDoctor(BaseModel):
    model_config = ConfigDict(extra='forbid')
    first_name : str | None = None
    last_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = Field(min_length=10, pattern=r"^[0-9]{10}$", default=None) 
    specialization: str | None = None
    department_id: int | None = None
    experience: float | None = Field(ge=0, default=None)
    availbilty: list[UpdateAvailbiliy] | None = None
    fees: Decimal | None = Field(gt=0, max_digits=10, decimal_places=2, default=None)

class DoctorStatusUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    is_active: bool

class DoctorFilterParams(BaseModel):
    q: str | None = Field(default=None, min_length=2)
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)
    availability: Day | None = None
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=10, ge=1, le=100)
    