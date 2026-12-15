
from datetime import date, time
from typing import Literal

from pydantic import BaseModel, field_validator


class AppointmentRequest(BaseModel):

    intent: Literal[
        "appointment_enquiry",
        "general_enquiry"
    ]

    department: str | None = None

    doctor_name: str | None = None

    appointment_date: date | None = None

    appointment_time: time | None = None

    @field_validator("department", "doctor_name")
    @classmethod
    def validate_names(cls, value):
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Value cannot be empty.")
        return value
