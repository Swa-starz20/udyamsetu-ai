from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    app_env: Literal["local", "test", "production"] = "local"
    app_origin: str = "http://localhost:8080"
    app_static: Path = ROOT / "frontend" / "dist"
    database_url: str
    checkpoint_database_url: str
    session_secret: SecretStr
    demo_access_code: SecretStr
    gemini_api_key: SecretStr = SecretStr("")
    gemini_free_tier_confirmed: bool = False
    gemini_model: str = "gemini-3.1-flash-lite"
    gemini_embedding_model: str = "gemini-embedding-2"
    ai_request_daily_limit: int = Field(0, ge=0)
    ai_request_minute_limit: int = Field(0, ge=0)
    ai_user_daily_limit: int = Field(0, ge=0)
    ai_token_budget: int = Field(0, ge=0)
    ai_request_timeout: int = Field(15, ge=2, le=25)

    @model_validator(mode="after")
    def validate_boundary(self):
        origin = urlsplit(self.app_origin)
        if origin.path or origin.query or origin.fragment or origin.username or not origin.hostname:
            raise ValueError("APP_ORIGIN must be a bare web origin without a trailing slash")
        if self.app_env == "production":
            if origin.scheme != "https":
                raise ValueError("Production requires an HTTPS origin")
        elif origin.hostname not in {"localhost", "127.0.0.1", "::1"} or origin.scheme not in {"http", "https"}:
            raise ValueError("Local execution requires a loopback web origin")
        if len(self.session_secret.get_secret_value()) < 32:
            raise ValueError("Initialize a session secret of at least 32 characters")
        if len(self.demo_access_code.get_secret_value()) < 16:
            raise ValueError("Initialize a demo access code of at least 16 characters")
        if not self.database_url.startswith("postgresql+psycopg://"):
            raise ValueError("Use a PostgreSQL psycopg SQLAlchemy URL")
        if not self.checkpoint_database_url.startswith("postgresql://"):
            raise ValueError("Use a PostgreSQL psycopg connection URL for checkpoints")
        return self

    @property
    def secure_cookie(self) -> bool:
        return self.app_origin.startswith("https://")

    @property
    def ai_enabled(self) -> bool:
        return (
            self.app_env != "test" and self.gemini_free_tier_confirmed
            and bool(self.gemini_api_key.get_secret_value())
            and min(self.ai_request_daily_limit, self.ai_request_minute_limit,
                    self.ai_user_daily_limit, self.ai_token_budget) > 0
        )


@lru_cache
def settings() -> Settings:
    return Settings()
