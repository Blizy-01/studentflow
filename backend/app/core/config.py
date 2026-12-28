"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Annotated

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_DEV_DEFAULT_SECRET = "change-me-in-production-use-a-long-random-secret-key"
_DISALLOWED_PROD_SECRETS = {
    "",
    _DEV_DEFAULT_SECRET,
    "replace-with-a-cryptographically-random-secret-key",
    "secret",
    "changeme",
}


class Settings(BaseSettings):
    """Typed application settings for StudentFlow."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    APP_NAME: str = "StudentFlow"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "sqlite+aiosqlite:///./studentflow.db"

    JWT_SECRET_KEY: str = _DEV_DEFAULT_SECRET
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Rate limiting for authentication endpoints
    RATE_LIMIT_ENABLED: bool = True
    AUTH_RATE_LIMIT_REQUESTS: int = 10
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 60
    TRUSTED_PROXIES: Annotated[list[str], NoDecode] = []

    CORS_ORIGINS: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    @field_validator("CORS_ORIGINS", "TRUSTED_PROXIES", mode="before")
    @classmethod
    def parse_csv_list(cls, value: str | list[str]) -> list[str]:
        """Parse comma-separated list from env string."""
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        """Fail fast if running outside development/test with an insecure JWT secret."""
        env = self.APP_ENV.strip().lower()
        if env not in {"development", "dev", "test", "testing"}:
            if self.JWT_SECRET_KEY in _DISALLOWED_PROD_SECRETS or len(self.JWT_SECRET_KEY) < 32:
                raise ValueError(
                    "Insecure JWT_SECRET_KEY for non-development environment. "
                    "Set a strong random secret (at least 32 characters)."
                )
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
