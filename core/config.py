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

    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    # database_url: str 
    test_database_name: str = "hospital_test_db2"
    # test_database_url: str

    secret_key: SecretStr
    refresh_token_secret: SecretStr
    algorithm:str = "HS256"
    access_token_expire_minutes:int = 15
    refresh_token_expire_day: int = 7

    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: str = 0

    smtp_host: str = "localhost"
    smtp_port: int = 587
    form_email: EmailStr
    smtp_user_name: str
    smtp_password: SecretStr

    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    sentry_dsn: str | None = None

    initial_admin_email:EmailStr = "aalim@deqode.com"
    initial_admin_password: SecretStr = "admin@@1234"

    admin_email_notification: EmailStr = "aalim@deqode.com"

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



    


