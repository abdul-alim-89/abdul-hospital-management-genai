
from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EnquiryInput(BaseModel):
    """Validates one incoming HMS patient enquiry."""

    model_config = ConfigDict(extra="forbid")

    enquiry_id: str = Field(min_length=1)
    category: str
    message: str = Field(min_length=1, max_length=2000)
    source: str = "synthetic_test"

    @field_validator("message")
    @classmethod
    def validate_message(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Enquiry message cannot be empty")

        return value


class AppointmentExtraction(BaseModel):
    """Validates structured information extracted by Groq."""

    model_config = ConfigDict(extra="forbid")

    enquiry_id: str

    intent: Literal[
        "appointment_booking",
        "general_question",
        "emergency",
        "unsupported",
        "other"
    ]

    department: str | None = None
    doctor_name: str | None = None

    appointment_date: date | None = None

    time_preference: Literal[
        "morning",
        "afternoon",
        "evening",
        "unspecified"
    ] = "unspecified"

    appointment_time: time | None = None

    needs_human_review: bool = False
    review_reason: str | None = None

    confidence: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_review_reason(self):
        if self.needs_human_review and not self.review_reason:
            raise ValueError(
                "Review reason is required when human review is needed"
            )

        if self.intent == "emergency" and not self.needs_human_review:
            raise ValueError(
                "Emergency enquiries must be escalated for human review"
            )

        return self


class BatchResult(BaseModel):
    """Tracks the result and usage of one batch item."""

    model_config = ConfigDict(extra="forbid")

    enquiry_id: str

    status: Literal[
        "completed",
        "review",
        "failed"
    ]

    extraction: AppointmentExtraction | None = None

    error: str | None = None
    review_reason: str | None = None

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)

    processing_time_ms: float = Field(default=0, ge=0)
    attempts: int = Field(default=1, ge=1)
