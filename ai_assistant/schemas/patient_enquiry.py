
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class AppointmentRequest(BaseModel):

    intent: Literal[
        "appointment_enquiry",
        "general_enquiry"
    ]

    department: Optional[str] = None

    appointment_date: Optional[date] = None

    time_preference: Optional[
        Literal["morning", "afternoon", "evening"]
    ] = None

    @field_validator("department")
    @classmethod
    def validate_department(cls, value):
        if value is not None:
            value = value.strip()

            if not value:
                raise ValueError("Department cannot be empty.")

        return value
