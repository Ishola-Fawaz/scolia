import pytest
from fastapi.testclient import TestClient

from tests.helpers import onboarded, register, signed_up

pytestmark = pytest.mark.usefixtures("db_tables")


def test_interests_are_seeded(client: TestClient) -> None:
    interests = client.get("/api/v1/interests").json()
    assert {"slug": "physics", "name": "Physics"} in interests


def test_onboarding_creates_public_profile(client: TestClient, outbox: list) -> None:
    csrf = signed_up(client, outbox)["csrf_token"]
    response = client.put(
        "/api/v1/profiles/me",
        json={
            "username": "Ada_L",
            "display_name": "  Ada  ",
            "bio": "",
            "interests": ["physics", "mathematics"],
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 200, response.text
    profile = response.json()
    assert profile["username"] == "ada_l" and profile["display_name"] == "Ada"
    assert profile["bio"] is None
    assert [i["slug"] for i in profile["interests"]] == ["mathematics", "physics"]

    public = TestClient(client.app).get("/api/v1/profiles/ADA_L")
    assert public.status_code == 200
    assert "email" not in public.text and "@example.com" not in public.text
    assert client.get("/api/v1/auth/session").json()["profile"]["username"] == "ada_l"


def test_usernames_are_unique(client: TestClient, outbox: list) -> None:
    onboarded(client, outbox, "ada@example.com", "ada")
    other = TestClient(client.app)
    csrf = signed_up(other, outbox, "bea@example.com")["csrf_token"]
    taken = other.put(
        "/api/v1/profiles/me", json={"username": "ADA"}, headers={"X-CSRF-Token": csrf}
    )
    assert taken.status_code == 409 and "username" in taken.json()["error"]["fields"]


@pytest.mark.parametrize("username", ["ab", "has space", "admin", "x" * 31, "émile"])
def test_bad_usernames_rejected(client: TestClient, outbox: list, username: str) -> None:
    csrf = signed_up(client, outbox)["csrf_token"]
    response = client.put(
        "/api/v1/profiles/me", json={"username": username}, headers={"X-CSRF-Token": csrf}
    )
    assert response.status_code == 422


def test_unknown_interest_rejected(client: TestClient, outbox: list) -> None:
    csrf = signed_up(client, outbox)["csrf_token"]
    response = client.put(
        "/api/v1/profiles/me",
        json={"username": "ada", "interests": ["alchemy"]},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 422 and "interests" in response.json()["error"]["fields"]


def test_profile_needs_signed_in_verified_user(client: TestClient, outbox: list) -> None:
    assert client.put("/api/v1/profiles/me", json={"username": "ada"}).status_code == 401
    register(client, "ada@example.com")  # Not verified, and not signed in.
    assert client.put("/api/v1/profiles/me", json={"username": "ada"}).status_code == 401


def test_editing_keeps_own_username(client: TestClient, outbox: list) -> None:
    csrf = onboarded(client, outbox, "ada@example.com", "ada")["csrf"]
    response = client.put(
        "/api/v1/profiles/me",
        json={"username": "ada", "bio": "Physics student"},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 200 and response.json()["bio"] == "Physics student"


def test_missing_profile_is_404(client: TestClient) -> None:
    response = client.get("/api/v1/profiles/nobody")
    assert response.status_code == 404 and response.json()["error"]["code"] == "not_found"
