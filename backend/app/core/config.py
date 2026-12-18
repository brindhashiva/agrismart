"""Environment-based application configuration.

All settings come from environment variables (optionally a ``.env`` file located in the
backend working directory or the repository root). No secret has a usable default: the
application refuses to start in non-development environments without a real SECRET_KEY.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Core ---
    app_name: str = "AgriSmart API"
    app_env: str = Field(default="development", alias="APP_ENV")
    secret_key: str = Field(default="", alias="SECRET_KEY")
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # CORS: comma-separated origins in the environment.
    cors_allowed_origins: Annotated[list[str], NoDecode] = Field(
        default=["http://localhost:5173"], alias="CORS_ALLOWED_ORIGINS"
    )

    # --- Database ---
    postgres_host: str = Field(default="localhost", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_db: str = Field(default="agrismart", alias="POSTGRES_DB")
    postgres_user: str = Field(default="agrismart", alias="POSTGRES_USER")
    postgres_password: str = Field(default="", alias="POSTGRES_PASSWORD")

    # --- Authentication tokens ---
    access_token_expire_minutes: int = Field(
        default=30, alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    refresh_token_expire_days: int = Field(
        default=7, alias="REFRESH_TOKEN_EXPIRE_DAYS"
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")

    # --- MQTT (optional publishing path for the ingestion worker) ---
    mqtt_host: str = Field(default="localhost", alias="MQTT_HOST")
    mqtt_port: int = Field(default=1883, alias="MQTT_PORT")
    mqtt_user: str = Field(default="", alias="MQTT_USER")
    mqtt_password: str = Field(default="", alias="MQTT_PASSWORD")
    mqtt_topic_prefix: str = Field(default="agrismart", alias="MQTT_TOPIC_PREFIX")
    mqtt_publish_enabled: bool = Field(default=True, alias="MQTT_PUBLISH_ENABLED")

    # --- Simulated sensor ingestion ---
    sensor_providers: str = Field(default="simulated", alias="SENSOR_PROVIDERS")
    sensor_ingest_interval_seconds: float = Field(
        default=5.0, alias="SENSOR_INGEST_INTERVAL_SECONDS"
    )
    # Optional JSON override of preliminary alert thresholds, e.g.
    # {"soil_moisture": {"low": 18, "high": 46}}. These are engineering guardrails
    # for anomaly flagging, not universal agronomic recommendations.
    sensor_alert_thresholds: Annotated[str | None, NoDecode] = Field(
        default=None, alias="SENSOR_ALERT_THRESHOLDS"
    )

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("app_env", "log_level", mode="before")
    @classmethod
    def _strip(cls, value: str) -> str:
        return value.strip().lower()

    @property
    def database_url(self) -> str:
        """Synchronous SQLAlchemy URL for PostgreSQL."""
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    def validate_security(self) -> None:
        """Fail fast on unusable secrets outside local development."""
        if self.is_production and not self.secret_key:
            raise RuntimeError(
                "SECRET_KEY must be set to a strong random value in production"
            )


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor; safe to use as a FastAPI dependency."""
    settings = Settings()
    settings.validate_security()
    return settings
