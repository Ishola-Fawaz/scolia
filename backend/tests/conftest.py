"""Tests run against a real PostgreSQL database whose name ends in _test.

Set DATABASE_URL to it, or leave it unset to use the database from backend/.env with
"_test" added to its name. Migrations run once per test session; tables are emptied after
each test, except the seeded list of interests.
"""

import os
import re

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.core.database import Base, get_engine


def _test_database_url() -> str:
    url = make_url(os.environ.get("DATABASE_URL") or get_settings().database_url)
    if not url.database.endswith("_test"):
        url = url.set(database=f"{url.database}_test")
    return url.render_as_string(hide_password=False)


os.environ["DATABASE_URL"] = _test_database_url()
os.environ["ENVIRONMENT"] = "test"
get_settings.cache_clear()
get_engine.cache_clear()

KEEP = {"interests", "alembic_version"}


@pytest.fixture(scope="session")
def database() -> str:
    url = os.environ["DATABASE_URL"]
    try:
        create_engine(url, connect_args={"connect_timeout": 3}).connect().close()
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"needs PostgreSQL ({make_url(url).database}): {type(exc).__name__}")
    command.upgrade(Config("alembic.ini"), "head")
    return url


def _truncate() -> None:
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables if t.name not in KEEP)
    with get_engine().begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} CASCADE"))


@pytest.fixture
def db_tables(database: str):
    # Before as well as after: migrations seed rows (like starter communities) that tests
    # shouldn't see.
    _truncate()
    yield
    _truncate()


@pytest.fixture(autouse=True)
def _fresh_rate_limits():
    from app.core import rate_limit

    rate_limit.reset()


@pytest.fixture
def client() -> TestClient:
    from app.main import create_app

    return TestClient(create_app())


@pytest.fixture
def outbox(monkeypatch) -> list[dict[str, str]]:
    """Emails the app sends, instead of logging them."""
    sent: list[dict[str, str]] = []

    def fake_send(to: str, subject: str, body: str) -> None:
        sent.append({"to": to, "subject": subject, "body": body})

    monkeypatch.setattr("app.modules.auth.service.send_email", fake_send)
    return sent


def link_token(email: dict[str, str]) -> str:
    match = re.search(r"\?token=([\w-]+)", email["body"])
    assert match, email["body"]
    return match.group(1)
