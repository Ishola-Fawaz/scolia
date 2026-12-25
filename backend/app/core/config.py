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

    # The resource library (docs/adr/0005-resource-library.md).
    # "local" keeps files in STORAGE_PATH (development and tests). "s3" uses a private bucket
    # on any S3-compatible service, such as Backblaze B2. "none" switches uploads off, and is
    # the default on staging and production until a bucket is set up.
    storage_backend: Literal["none", "local", "s3"] = "local"
    storage_path: str = "storage"
    storage_endpoint: str = ""  # for example https://s3.eu-central-003.backblazeb2.com
    storage_region: str = ""  # for example eu-central-003
    storage_bucket: str = ""
    storage_access_key_id: str = ""
    storage_secret_access_key: SecretStr = SecretStr("")
    upload_max_mb: int = 25
    upload_quota_mb: int = 500
    # ClamAV's clamd as host:port. Empty: Scolia's own checks only, labelled "Not
    # virus-scanned" (Render's free plan doesn't have the memory clamd needs).
    clamav_address: str = ""
    # "process" inspects each file in a separate, limited process. "inline" is for tests.
    file_checks: Literal["process", "inline"] = "process"

    # Copyright notices (docs/ARCHITECTURE.md 10.3). Admins handle them; each new notice is
    # also emailed here when it's set.
    copyright_email: str = ""
    # Upheld notices against one member before they can't upload, and before suspension.
    copyright_strikes_no_uploads: int = 2
    copyright_strikes_suspend: int = 3

    @field_validator("database_url")
    @classmethod
    def _psycopg_driver(cls, value: str) -> str:
        """Accept connection strings as providers such as Neon give them."""
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix) :]
        return value

    @field_validator("storage_backend", mode="before")
    @classmethod
    def _empty_means_off(cls, value: object) -> object:
        """Render can create a setting with no value; that means the library is off."""
        return "none" if value == "" else value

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
            if "storage_backend" not in self.model_fields_set:
                self.storage_backend = "none"  # the library stays off until a bucket is set
            elif self.storage_backend == "local":
                raise ValueError(
                    "STORAGE_BACKEND=local would lose every file at the next deploy. "
                    "Use s3 or none. See docs/DEPLOYMENT.md."
                )
        if self.storage_backend == "s3":
            missing = [
                name
                for name, ok in (
                    ("STORAGE_ENDPOINT", self.storage_endpoint.startswith("https://")),
                    ("STORAGE_REGION", bool(self.storage_region)),
                    ("STORAGE_BUCKET", bool(self.storage_bucket)),
                    ("STORAGE_ACCESS_KEY_ID", bool(self.storage_access_key_id)),
                    (
                        "STORAGE_SECRET_ACCESS_KEY",
                        bool(self.storage_secret_access_key.get_secret_value()),
                    ),
                )
                if not ok
            ]
            if missing:
                raise ValueError(
                    f"STORAGE_BACKEND=s3 needs: {', '.join(missing)} (an https:// endpoint). "
                    "See docs/DEPLOYMENT.md."
                )
        return self

    @property
    def show_docs(self) -> bool:
        return self.environment != "production"

    @property
    def secure_cookies(self) -> bool:
        return self.environment in ("staging", "production")

    @property
    def upload_max_bytes(self) -> int:
        return self.upload_max_mb * 1024 * 1024

    @property
    def upload_quota_bytes(self) -> int:
        return self.upload_quota_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
