"""Application settings loaded from the environment."""

import secrets
from functools import lru_cache
from typing import Literal, Self

from pydantic import Field, PostgresDsn, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LogLevel = Literal["debug", "info", "warning", "error"]
Environment = Literal["development", "test", "production"]


class Settings(BaseSettings):
    """Runtime configuration.

    Values come from environment variables; a local .env file is read
    for convenience during development. Unknown keys in that file are
    rejected so that a typo does not pass silently.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
        case_sensitive=False,
    )

    port: int = Field(default=8080, ge=1, le=65535)
    log_level: LogLevel = "info"
    environment: Environment = "development"
    app_version: str = "0.0.0-dev"

    # No default on purpose: the service must not connect somewhere
    # else when the configuration is missing.
    database_url: PostgresDsn
    cache_url: str | None = None
    broker_url: str | None = None
    cache_ttl: int = Field(default=3600, ge=1, le=3600)
    attempts: int = Field(default=3, ge=1, le=8)
    signing_key: SecretStr = Field(
        default_factory=lambda: SecretStr(secrets.token_urlsafe(48)), min_length=32
    )
    web_origin: str = "http://localhost:5173"
    login_limit: int = Field(default=10, ge=1)

    @model_validator(mode="after")
    def require_production_key(self) -> Self:
        if self.environment == "production" and "signing_key" not in self.model_fields_set:
            raise ValueError("SIGNING_KEY is required in production")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings, built once."""
    return Settings()  # type: ignore[call-arg]
