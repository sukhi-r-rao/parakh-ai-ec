"""Application settings, read from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All runtime configuration. See .env.example for every variable."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "production"] = "development"
    database_url: str = "postgresql+psycopg://parakh:parakh@localhost:5432/parakh"
    redis_url: str = "redis://localhost:6379/0"
    s3_endpoint: str = "localhost:9000"
    s3_access_key: str = "parakh"
    s3_secret_key: str = "parakh-secret"
    s3_bucket: str = "parakh-uploads"
    s3_secure: bool = False
    health_timeout_seconds: float = 2.0


@lru_cache
def get_settings() -> Settings:
    """Return the settings, loaded once per process."""
    return Settings()
