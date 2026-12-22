"""Settings, read from environment variables or backend/.env."""

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "test", "staging", "production"] = "development"
    database_url: str = "postgresql+psycopg://scolia@localhost:5432/scolia"
    cors_origins: list[str] = ["http://localhost:5173"]
    log_level: str = "INFO"

    # Where links in emails point. On Render it defaults to the service's own address.
    frontend_url: str = "http://localhost:5173"
    render_external_url: str | None = None  # set by Render

    # "console" writes emails to the log (development and tests only).
    # "smtp" sends them through any provider's SMTP server.
    email_backend: Literal["console", "smtp"] = "console"
    email_from: str = ""  # for example: Scolia <no-reply@example.org>
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_security: Literal["starttls", "ssl", "none"] = "starttls"
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_timeout_seconds: int = 10

    # How many proxies sit in front of the API and add to X-Forwarded-For. 0 means the
    # API is reached directly. Getting this right keeps rate limits per visitor.
    trusted_proxies: int = 0

    # Where background jobs run (docs/adr/0002-background-jobs.md):
    # "thread"   inside the API process, as on Render's free plan and in development
    # "separate" only in `python -m app.worker`, as in Docker Compose
    # "inline"   straight after each commit, in the same thread (tests)
    worker: Literal["thread", "separate", "inline"] = "thread"

    # The built web app (frontend/dist). When set, the API also serves the app, so one
    # container is the whole site (used on Render).
    web_dist: str | None = None

    session_days: int = 30
    minimum_age: int = 16
    # Bump a version when a policy changes materially; users then accept again.
    terms_version: str = "2026-12-draft"
    privacy_version: str = "2026-12-draft"

    # Reputation needed for privileges (docs/ARCHITECTURE.md 8.5). Moderators skip these.
    downvote_reputation: int = 15
    create_community_reputation: int = 50

    @field_validator("database_url")
    @classmethod
    def _psycopg_driver(cls, value: str) -> str:
        """Accept connection strings as providers such as Neon give them."""
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix) :]
        return value

    @field_validator("trusted_proxies")
    @classmethod
    def _not_negative(cls, value: int) -> int:
        if value < 0:
            raise ValueError("TRUSTED_PROXIES can't be negative.")
        return value

    @model_validator(mode="after")
    def _deployment_rules(self) -> "Settings":
        if self.render_external_url and "frontend_url" not in self.model_fields_set:
            self.frontend_url = self.render_external_url.rstrip("/")
        if (
            self.frontend_url not in self.cors_origins
            and "cors_origins" not in self.model_fields_set
        ):
            self.cors_origins = [*self.cors_origins, self.frontend_url]
        if self.environment in ("staging", "production"):
            missing = [
                name
                for name, ok in (
                    ("EMAIL_BACKEND=smtp", self.email_backend == "smtp"),
                    ("SMTP_HOST", bool(self.smtp_host)),
                    ("EMAIL_FROM", bool(self.email_from)),
                )
                if not ok
            ]
            if missing:
                # Without email nobody can confirm an account, so refuse to start.
                raise ValueError(
                    f"{self.environment} needs real email. Set: {', '.join(missing)}. "
                    "See docs/DEPLOYMENT.md."
                )
        return self

    @property
    def show_docs(self) -> bool:
        return self.environment != "production"

    @property
    def secure_cookies(self) -> bool:
        return self.environment in ("staging", "production")


@lru_cache
def get_settings() -> Settings:
    return Settings()
