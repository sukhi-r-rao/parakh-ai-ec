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
    # Anonymous uploads per IP address (specification section 15).
    analyze_rate_limit: str = "20/hour"
    # Empty means "use redis_url".
    ratelimit_storage_uri: str = ""
    # Hours before uploads and anonymous results are deleted.
    retention_hours: int = 24
    # Text and image requests wait this long before answering 202.
    sync_wait_seconds: float = 15.0
    # Pause between job stages in the mock detectors, so progress is visible.
    mock_stage_delay_seconds: float = 0.4
    # Path to the trained audio checkpoint. Empty means audio results are mock ones.
    audio_model_path: str = ""
    # Folder holding the ready-made image, face and text models. Empty means mock results.
    models_dir: str = ""
    # Signs sign-in tokens. Required in production.
    jwt_secret: str = ""


@lru_cache
def get_settings() -> Settings:
    """Return the settings, loaded once per process."""
    return Settings()
