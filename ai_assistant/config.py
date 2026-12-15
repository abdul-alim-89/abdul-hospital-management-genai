
from functools import lru_cache
from pathlib import Path
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class AISettings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    groq_api_key: SecretStr

    model: str = "llama-3.3-70b-versatile"

    timeout: float = Field(default=15.0, gt=0)

    max_retries: int = Field(default=2, ge=0, le=5)

    max_input_tokens: int = Field(default=3000, gt=0)

    max_output_tokens: int = Field(default=500, gt=0)

    input_price_per_million: float = Field(default=0.0, ge=0)

    output_price_per_million: float = Field(default=0.0, ge=0)

    llm_provider: str
    
    aws_region: str = "ap-south-1"
    
    bedrock_model_id: str = ""

    @field_validator("model")
    @classmethod
    def validate_model(cls, value):
        if not value.strip():
            raise ValueError("Model name cannot be empty")
        return value

@lru_cache
def get_ai_settings() -> AISettings:
    return AISettings()

# print(get_ai_settings())