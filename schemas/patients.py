from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class Address(BaseModel):
    model_config = ConfigDict(extra='forbid')
    address_line_1: str
    address_line_2: str | None = None
    city: str
    state_id: int = Field(gt=0)
    pincode: str = Field(min_length=6, pattern=r"^[0-9]{6}$")
    country_id: int = Field(gt=0, default=1)

class AddressUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    address_line_1: str | None = None
    address_line_2: str | None = None
    city: str | None = None
    state_id: int | None = None
    pincode: str | None = Field(default=None, min_length=6, pattern=r"^[0-9]{6}$")
    country_id: int | None = None

    
class PatientCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    first_name: str = Field(min_length=1, pattern=r"^[A-Za-z]+$")
    last_name: str  = Field(min_length=1, pattern=r"^[A-Za-z]+$")
    email: EmailStr | None = None
    phone: str = Field(min_length=10, pattern=r"^[0-9]{10}$")
    gender: Literal["male", "female", "other"]
    dob: date | None = None
    age: int = Field(gt=0)
    blood_group: Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"] | None = None
    aadhaar_number: str | None = None
    address: Address | None = None

    @field_validator("dob")
    @classmethod
    def validate_dob(cls, val):
        if val is not None and val > date.today():
            raise ValueError("date of birth can not be in the future")
        return val

class PatientsOut(BaseModel):
    id: int
    patient_code: str
    first_name: str
    last_name: str
    email: EmailStr | None
    phone: str = Field(min_length=10, pattern=r"^[0-9]{10}$")
    gender: Literal["male", "female", "other"]
    age: int = Field(gt=0)

class PatientUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    first_name: str | None = Field(default=None, pattern=r"^[A-Za-z]+$")
    last_name: str | None = Field(default=None, pattern=r"^[A-Za-z]+$")
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=10, pattern=r"^[0-9]{10}$")
    gender: Literal["male", "female", "other"] | None = None
    dob: date | None = None
    age: int | None = Field(default=None, gt=0)
    aadhaar_number: str | None = None
    blood_group: Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"] | None = None
    address: AddressUpdate | None = None

    @field_validator("dob")
    @classmethod
    def validate_dob(cls, val):
        if val is not None and val > date.today():
            raise ValueError("date of birth can not be in the future")
        return val

class PatientFilterParams(BaseModel):
    phone: str | None = None
    name: str | None = None
    aadhaar_number: str | None = None
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=10, ge=1, le=100)
    

