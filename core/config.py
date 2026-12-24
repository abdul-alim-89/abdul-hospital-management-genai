from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import EmailStr, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

#print(BASE_DIR)

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        extra="ignore"
    )

    app_name: str = "City Hospital"
    environment: Literal["development", "test", "production"] = "development"
    debug: bool = True


    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: str = 0

   

    # grafana_admin_password: str = "admin"

    LOG_LEVEL: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = "INFO"

    allow_origins: list[str] = ["*"]

@lru_cache 
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
# print(settings)



    


