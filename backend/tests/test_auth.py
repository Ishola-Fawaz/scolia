import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.database import get_engine
from app.modules.users.models import PolicyAcceptance, User
from tests.conftest import link_token
from tests.helpers import PASSWORD, register, signed_up

pytestmark = pytest.mark.usefixtures("db_tables")


def login(client: TestClient, email: str, password: str = PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_register_verify_and_session(client: TestClient, outbox: list) -> None:
    response = register(client, "  Ada@Example.com ")
    assert response.status_code == 202
    assert len(outbox) == 1 and outbox[0]["to"] == "ada@example.com"

    session = client.post("/api/v1/auth/verify-email", json={"token": link_token(outbox[0])})
    assert session.status_code == 200
    body = session.json()
    assert body["user"]["email_verified"] is True and body["profile"] is None
    assert "password" not in session.text and "hash" not in session.text

    cookie = session.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert client.get("/api/v1/auth/session").json()["user"]["email"] == "ada@example.com"


def test_registration_records_policies_and_age(client: TestClient, outbox: list) -> None:
    register(client, "ada@example.com")
    from sqlalchemy.orm import Session

    with Session(get_engine()) as db:
        user = db.scalar(select(User))
        assert user.age_confirmed_at is not None
        assert db.scalar(select(func.count()).select_from(PolicyAcceptance)) == 2


@pytest.mark.parametrize("field", ["age_confirmed", "policies_accepted"])
def test_registration_requires_age_and_policies(client: TestClient, field: str) -> None:
    data = {"email": "a@example.com", "password": PASSWORD, "age_confirmed": True}
    data["policies_accepted"] = True
    data[field] = False
    response = client.post("/api/v1/auth/register", json=data)
    assert response.status_code == 422
    assert field in response.json()["error"]["fields"]


def test_existing_email_gets_the_same_response(client: TestClient, outbox: list) -> None:
    first = register(client, "ada@example.com")
    client.post("/api/v1/auth/verify-email", json={"token": link_token(outbox[0])})
    again = register(client, "ada@example.com", "a different password")
    assert again.status_code == first.status_code and again.json() == first.json()
    assert "already have one" in outbox[-1]["body"]  # The owner is told instead.


def test_wrong_password_and_unknown_email_look_the_same(client: TestClient, outbox: list) -> None:
    signed_up(client, outbox)
    client.cookies.clear()
    wrong = login(client, "ada@example.com", "wrong password!")
    unknown = login(client, "nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_unverified_account_cannot_sign_in(client: TestClient, outbox: list) -> None:
    register(client, "ada@example.com")
    response = login(client, "ada@example.com")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "email_not_verified"
    assert len(outbox) == 2  # A fresh link was sent.
    assert "set-cookie" not in response.headers


def test_links_work_once(client: TestClient, outbox: list) -> None:
    register(client, "ada@example.com")
    token = link_token(outbox[0])
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    again = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert again.status_code == 400 and again.json()["error"]["code"] == "invalid_link"


def test_new_link_replaces_old_one(client: TestClient, outbox: list) -> None:
    register(client, "ada@example.com")
    client.post("/api/v1/auth/resend-verification", json={"email": "ada@example.com"})
    old, new = link_token(outbox[0]), link_token(outbox[1])
    assert client.post("/api/v1/auth/verify-email", json={"token": old}).status_code == 400
    assert client.post("/api/v1/auth/verify-email", json={"token": new}).status_code == 200


def test_sign_in_rotates_session(client: TestClient, outbox: list) -> None:
    signed_up(client, outbox)
    first = client.cookies["scolia_session"]
    assert login(client, "ada@example.com").status_code == 200
    assert client.cookies["scolia_session"] != first
    other = TestClient(client.app, cookies={"scolia_session": first})
    assert other.get("/api/v1/auth/session").status_code == 401  # The old ID no longer works.


def test_logout_needs_csrf_token(client: TestClient, outbox: list) -> None:
    csrf = signed_up(client, outbox)["csrf_token"]
    refused = client.post("/api/v1/auth/logout")
    assert refused.status_code == 403 and refused.json()["error"]["code"] == "csrf_failed"
    wrong = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": "guess"})
    assert wrong.status_code == 403

    assert client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf}).status_code == 204
    assert client.get("/api/v1/auth/session").status_code == 401


def test_password_reset_signs_out_everywhere(client: TestClient, outbox: list) -> None:
    signed_up(client, outbox)
    stolen = TestClient(client.app, cookies={"scolia_session": client.cookies["scolia_session"]})

    unknown = client.post("/api/v1/auth/password-reset", json={"email": "nobody@example.com"})
    known = client.post("/api/v1/auth/password-reset", json={"email": "ada@example.com"})
    assert unknown.json() == known.json() and known.status_code == 202
    assert len(outbox) == 2  # Only the real account got an email.

    new_password = "an even better passphrase"
    token = link_token(outbox[-1])
    reset = client.post(
        "/api/v1/auth/password-reset/confirm", json={"token": token, "password": new_password}
    )
    assert reset.status_code == 204
    assert stolen.get("/api/v1/auth/session").status_code == 401
    assert login(client, "ada@example.com").status_code == 401
    assert login(client, "ada@example.com", new_password).status_code == 200
    reuse = client.post(
        "/api/v1/auth/password-reset/confirm", json={"token": token, "password": new_password}
    )
    assert reuse.status_code == 400


def test_short_password_rejected(client: TestClient) -> None:
    response = register(client, "ada@example.com", "short")
    assert response.status_code == 422
    assert "password" in response.json()["error"]["fields"]
    assert "short" not in response.text  # The submitted value is never echoed back.


def test_sign_in_is_rate_limited(client: TestClient) -> None:
    codes = [login(client, "ada@example.com", "wrong password!").status_code for _ in range(11)]
    assert codes[:10] == [401] * 10 and codes[10] == 429
