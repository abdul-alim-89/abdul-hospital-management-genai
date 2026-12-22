
from pydantic import BaseModel, Field, ConfigDict, field_validator


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=2, max_length=2000)
    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str):

        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty or whitespace")

        return value

class ChatResponse(BaseModel):

    request_id: str
    reply: str
    provider: str
    fallback: bool
    input_tokens: int
    output_tokens: int