from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class AppointmentRequest(BaseModel):
    """Validated extraction of a patient's request; not a booking command."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    intent: Literal[
        "book_appointment",
        "cancel_appointment",
        "find_doctor",
        "find_availability",
        "hospital_information",
        "medical_question",
        "out_of_scope",
        "unclear",
    ]
    department: str | None = None
    doctor_name: str | None = None
    appointment_date: date | None = None
    appointment_time: time | None = None
    preferred_time: Literal["morning", "afternoon", "evening"] | None = None
    missing_information: list[str] = Field(default_factory=list)
    clarification_required: bool = False
    clarification_question: str | None = None

    @field_validator("department", "doctor_name", "clarification_question")
    @classmethod
    def validate_optional_text(cls, value):
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Value cannot be empty; use null when absent.")
        return value

    @model_validator(mode="after")
    def validate_clarification(self):
        if self.clarification_required and not self.clarification_question:
            raise ValueError(
                "clarification_question is required when clarification_required is true."
            )
        return self
