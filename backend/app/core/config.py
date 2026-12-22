"""Settings, read from environment variables or backend/.env."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "test", "staging", "production"] = "development"
    database_url: str = "postgresql+psycopg://scolia@localhost:5432/scolia"
    cors_origins: list[str] = ["http://localhost:5173"]
    log_level: str = "INFO"

    # Where links in emails point.
    frontend_url: str = "http://localhost:5173"
    # "console" writes emails to the log. A real provider is needed before launch.
    email_backend: Literal["console"] = "console"

    session_days: int = 30
    minimum_age: int = 16
    # Bump a version when a policy changes materially; users then accept again.
    terms_version: str = "2026-12-draft"
    privacy_version: str = "2026-12-draft"

    # Reputation needed for privileges (docs/ARCHITECTURE.md 8.5). Moderators skip these.
    downvote_reputation: int = 15
    create_community_reputation: int = 50

    @property
    def show_docs(self) -> bool:
        return self.environment != "production"

    @property
    def secure_cookies(self) -> bool:
        return self.environment in ("staging", "production")


@lru_cache
def get_settings() -> Settings:
    return Settings()
