from fastapi.testclient import TestClient

from tests.conftest import link_token

PASSWORD = "correct horse battery"


def register(client: TestClient, email: str, password: str = PASSWORD):
    return client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "age_confirmed": True,
            "policies_accepted": True,
        },
    )


def signed_up(client: TestClient, outbox: list, email: str = "ada@example.com") -> dict:
    """Register and verify, leaving the client signed in. Returns the session body."""
    assert register(client, email).status_code == 202
    response = client.post("/api/v1/auth/verify-email", json={"token": link_token(outbox[-1])})
    assert response.status_code == 200, response.text
    return response.json()


def onboarded(client: TestClient, outbox: list, email: str, username: str) -> dict:
    csrf = signed_up(client, outbox, email)["csrf_token"]
    response = client.put(
        "/api/v1/profiles/me", json={"username": username}, headers={"X-CSRF-Token": csrf}
    )
    assert response.status_code == 200, response.text
    return {"csrf": csrf, "profile": response.json()}
