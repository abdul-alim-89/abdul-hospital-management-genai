from datetime import date, datetime, time
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AppointmentStatus(str, Enum):
    PENDING = "PENDING"
    CANCEL = "CANCEL"
    CONFIRM = "CONFIRM"

class GetTimeSlots(BaseModel):
    model_config = ConfigDict(extra='forbid')
    doctor_id: int = Field(gt=0)
    appointment_date: date

    @field_validator("appointment_date")
    @classmethod
    def validate_appointment_date(cls, val):

        if val < date.today():
            raise ValueError("Appointment date cannot be in the past.")
        
        return val

class CreateAppointment(BaseModel):
    model_config = ConfigDict(extra='forbid')
    patient_id: int = Field(gt=0)
    doctor_id: int = Field(gt=0)
    appointment_date: date
    appointment_time: time

    @field_validator("appointment_date")
    @classmethod
    def validate_appointment_date(cls, val):

        if val < date.today():
            raise ValueError("Appointment date cannot be in the past.")
        
        return val

class AppointmentStatusUpdate(BaseModel):
    status: AppointmentStatus

class AppointmentOut(BaseModel):
    id: int = Field(gt=0)
    fees: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    appointment_date: date
    appointment_time: time
    status: AppointmentStatus

class AppointstatuOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fees: Decimal
    appointment_time: time
    status: str
    patient_id: int
    doctor_id: int
    appointment_date: date
    note: str | None = None

class PatientShortOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    phone: str
    patient_code: str
    gender: str
    age: int


class DoctorShortOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str


class FullAppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    doctor_id: int
    appointment_date: date
    appointment_time: time
    fees: Decimal
    status: str
    note: str | None = None
    created_by: int
    created_at: datetime
    updated_at: datetime

    patient: PatientShortOut
    doctor: DoctorShortOut


