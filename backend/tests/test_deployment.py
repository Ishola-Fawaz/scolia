"""Staging and production behaviour: settings rules, visitor addresses, email and
serving the web app from the API. None of these need the database."""

import logging
import smtplib

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from starlette.requests import Request

from app.core.client_ip import client_ip
from app.core.config import Settings, get_settings
from app.integrations import email
from app.main import create_app

SMTP_ENV = {
    "EMAIL_BACKEND": "smtp",
    "SMTP_HOST": "smtp.example.org",
    "EMAIL_FROM": "Scolia <no-reply@scolia.example.org>",
}


@pytest.fixture(autouse=True)
def default_storage(monkeypatch):
    """The test suite stores uploads in a folder, which staging rightly refuses."""
    monkeypatch.delenv("STORAGE_BACKEND", raising=False)


@pytest.fixture
def env(monkeypatch):
    """Set environment variables for one test, with fresh settings before and after."""

    def apply(**values: str) -> None:
        for key, value in values.items():
            monkeypatch.setenv(key, value)
        get_settings.cache_clear()

    yield apply
    monkeypatch.undo()
    get_settings.cache_clear()


# Settings


def staging(**overrides) -> Settings:
    values = {"environment": "staging", "email_backend": "smtp", "smtp_host": "smtp.example.org"}
    values["email_from"] = "Scolia <no-reply@example.org>"
    return Settings(_env_file=None, **{**values, **overrides})


def test_staging_refuses_to_start_without_email() -> None:
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, environment="staging")
    message = str(error.value)
    assert "EMAIL_BACKEND=smtp" in message and "SMTP_HOST" in message and "EMAIL_FROM" in message
    assert staging().secure_cookies is True


def test_staging_keeps_the_library_off_until_a_bucket_is_set() -> None:
    assert staging().storage_backend == "none"
    assert staging(storage_backend="").storage_backend == "none"  # set on Render, but empty
    with pytest.raises(ValidationError, match="lose every file"):
        staging(storage_backend="local")
    with pytest.raises(ValidationError) as error:
        staging(storage_backend="s3", storage_endpoint="http://insecure.example")
    message = str(error.value)
    assert "STORAGE_ENDPOINT" in message and "STORAGE_BUCKET" in message
    bucket = staging(
        storage_backend="s3",
        storage_endpoint="https://s3.eu-central-003.backblazeb2.com",
        storage_region="eu-central-003",
        storage_bucket="scolia-files",
        storage_access_key_id="key-id",
        storage_secret_access_key="secret",
    )
    assert bucket.storage_backend == "s3"
    assert Settings(_env_file=None).storage_backend == "local"  # development


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        (
            "postgres://u:p@host/db?sslmode=require",
            "postgresql+psycopg://u:p@host/db?sslmode=require",
        ),
        ("postgresql://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
    ],
)
def test_database_urls_are_accepted_as_providers_give_them(given: str, expected: str) -> None:
    assert Settings(_env_file=None, database_url=given).database_url == expected


def test_render_address_becomes_the_frontend_url() -> None:
    settings = staging(render_external_url="https://scolia-staging.onrender.com/")
    assert settings.frontend_url == "https://scolia-staging.onrender.com"
    assert "https://scolia-staging.onrender.com" in settings.cors_origins
    custom = staging(
        render_external_url="https://scolia-staging.onrender.com",
        frontend_url="https://staging.scolia.example.org",
    )
    assert custom.frontend_url == "https://staging.scolia.example.org"


def test_trusted_proxies_cant_be_negative() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, trusted_proxies=-1)


# Visitor addresses


def request_from(peer: str, *forwarded: str) -> Request:
    headers = [(b"x-forwarded-for", value.encode()) for value in forwarded]
    return Request({"type": "http", "headers": headers, "client": (peer, 1234)})


@pytest.mark.parametrize(
    ("hops", "forwarded", "expected"),
    [
        (0, ["203.0.113.9"], "10.0.0.2"),  # no proxy: the header is ignored
        (1, ["203.0.113.9"], "203.0.113.9"),
        (1, ["6.6.6.6, 203.0.113.9"], "203.0.113.9"),  # the visitor invented 6.6.6.6
        (2, ["6.6.6.6, 203.0.113.9, 10.0.0.7"], "203.0.113.9"),
        (1, ["6.6.6.6", "203.0.113.9"], "203.0.113.9"),  # repeated headers count as one list
        # Render: the visitor, Render's edge, an internal hop; with and without a faked entry
        (3, ["203.0.113.9, 198.51.100.4, 10.0.0.7"], "203.0.113.9"),
        (3, ["6.6.6.6, 203.0.113.9, 198.51.100.4, 10.0.0.7"], "203.0.113.9"),
        (3, ["203.0.113.9, 10.0.0.7"], "203.0.113.9"),  # fewer entries than proxies
        (1, [], "10.0.0.2"),
    ],
)
def test_client_ip_trusts_only_known_proxies(env, hops, forwarded, expected) -> None:
    env(TRUSTED_PROXIES=str(hops))
    assert client_ip(request_from("10.0.0.2", *forwarded)) == expected


def test_client_check_shows_what_the_api_sees(env) -> None:
    env(TRUSTED_PROXIES="1")
    client = TestClient(create_app())
    body = client.get(
        "/api/v1/health/client", headers={"X-Forwarded-For": "6.6.6.6, 203.0.113.9"}
    ).json()
    assert body == {
        "client_ip": "203.0.113.9",
        "forwarded_for": "6.6.6.6, 203.0.113.9",
        "trusted_proxies": 1,
    }
    env(ENVIRONMENT="production", **SMTP_ENV)
    assert TestClient(create_app()).get("/api/v1/health/client").status_code == 404


# Email


class FakeSMTP:
    sent: list = []
    calls: list = []
    fail = False

    def __init__(self, host, port, timeout=None, context=None):
        FakeSMTP.calls.append(("connect", type(self).__name__, host, port))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self, context=None):
        FakeSMTP.calls.append(("starttls",))

    def login(self, user, password):
        FakeSMTP.calls.append(("login", user, password))
        if FakeSMTP.fail:
            raise smtplib.SMTPAuthenticationError(535, b"bad key")

    def send_message(self, message):
        FakeSMTP.sent.append(message)


class FakeSMTPSSL(FakeSMTP):
    pass


@pytest.fixture
def smtp(monkeypatch):
    FakeSMTP.sent, FakeSMTP.calls, FakeSMTP.fail = [], [], False
    monkeypatch.setattr(email.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(email.smtplib, "SMTP_SSL", FakeSMTPSSL)
    return FakeSMTP


def test_smtp_sends_with_starttls_and_login(env, smtp) -> None:
    env(**SMTP_ENV, SMTP_PORT="2587", SMTP_USERNAME="resend", SMTP_PASSWORD="re_key")
    assert email.send_email("ada@example.org", "Confirm your email", "Open this link.") is True
    assert smtp.calls == [
        ("connect", "FakeSMTP", "smtp.example.org", 2587),
        ("starttls",),
        ("login", "resend", "re_key"),
    ]
    message = smtp.sent[0]
    assert message["To"] == "ada@example.org" and message["Subject"] == "Confirm your email"
    assert message["From"] == "Scolia <no-reply@scolia.example.org>"
    assert message["Message-ID"].endswith("@scolia.example.org>")
    assert message.get_content().strip() == "Open this link."


def test_smtp_over_ssl_uses_the_ssl_client(env, smtp) -> None:
    env(**SMTP_ENV, SMTP_PORT="2465", SMTP_SECURITY="ssl")
    assert email.send_email("ada@example.org", "Hi", "Body") is True
    assert smtp.calls == [("connect", "FakeSMTPSSL", "smtp.example.org", 2465)]


def test_smtp_failures_are_logged_without_the_address(env, smtp, caplog) -> None:
    env(**SMTP_ENV, SMTP_USERNAME="resend", SMTP_PASSWORD="wrong")
    smtp.fail = True
    with caplog.at_level(logging.INFO, logger="scolia"):
        assert email.send_email("ada@example.org", "Reset your password", "Secret link") is False
    assert "email failed" in caplog.text
    assert "ada@example.org" not in caplog.text and "Secret link" not in caplog.text
    assert smtp.sent == []


def test_console_email_is_logged_in_development(env, caplog) -> None:
    env(ENVIRONMENT="development")
    with caplog.at_level(logging.INFO, logger="scolia"):
        assert email.send_email("ada@example.org", "Hi", "Body") is True
    assert any(record.getMessage() == "email" for record in caplog.records)


# Serving the web app


@pytest.fixture
def site(tmp_path, env):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "brand").mkdir()
    (dist / "index.html").write_text("<title>Scolia</title>")
    (dist / "assets" / "app-abc123.js").write_text("console.log(1)")
    (dist / "brand" / "logo.svg").write_text("<svg/>")
    (tmp_path / "secret.txt").write_text("do not serve")
    env(WEB_DIST=str(dist))
    return TestClient(create_app())


def test_pages_get_the_app_and_assets_are_cached(site) -> None:
    home = site.get("/")
    assert home.text == "<title>Scolia</title>" and home.headers["cache-control"] == "no-cache"
    assert home.headers["x-content-type-options"] == "nosniff"
    assert home.headers["x-frame-options"] == "DENY"
    assert site.get("/q/some-question").text == "<title>Scolia</title>"
    asset = site.get("/assets/app-abc123.js")
    assert asset.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert site.get("/brand/logo.svg").headers["cache-control"] == "public, max-age=3600"


def test_head_requests_get_headers_without_a_body(site) -> None:
    for path in ("/", "/q/some-question", "/assets/app-abc123.js"):
        response = site.head(path)
        assert response.status_code == 200 and response.content == b""
    assert site.head("/").headers["cache-control"] == "no-cache"


def test_api_paths_never_return_the_app(site) -> None:
    assert site.get("/api/v1/health").json() == {"status": "ok"}
    missing = site.get("/api/v1/nowhere")
    assert missing.status_code == 404 and missing.json()["error"]["code"] == "not_found"


def test_files_outside_the_build_are_never_served(site) -> None:
    for path in ("/..%2fsecret.txt", "/assets/..%2f..%2fsecret.txt", "/%2e%2e/secret.txt"):
        response = site.get(path)
        assert "do not serve" not in response.text


def test_missing_build_fails_at_startup(tmp_path, env) -> None:
    env(WEB_DIST=str(tmp_path))
    with pytest.raises(RuntimeError, match="Build the frontend first"):
        create_app()


def test_hsts_is_sent_only_when_cookies_are_secure(env) -> None:
    assert "strict-transport-security" not in TestClient(create_app()).get("/api/v1/health").headers
    env(ENVIRONMENT="staging", **SMTP_ENV)
    headers = TestClient(create_app()).get("/api/v1/health").headers
    assert headers["strict-transport-security"] == "max-age=31536000"
    assert headers["x-robots-tag"] == "noindex, nofollow"
    env(ENVIRONMENT="production", **SMTP_ENV)
    assert "x-robots-tag" not in TestClient(create_app()).get("/api/v1/health").headers


def test_an_unreachable_database_gives_a_retryable_error(env) -> None:
    from app.core.database import get_engine

    env(DATABASE_URL="postgresql+psycopg://scolia@127.0.0.1:1/nowhere")
    get_engine.cache_clear()
    try:
        response = TestClient(create_app()).get("/api/v1/feed")
    finally:
        get_engine.cache_clear()
    assert response.status_code == 503 and response.headers["retry-after"] == "5"
    assert response.json()["error"]["code"] == "database_unavailable"
