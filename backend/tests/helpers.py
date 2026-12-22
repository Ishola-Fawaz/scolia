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


def member(app, outbox: list, username: str) -> TestClient:
    """A signed-in member with a profile; their CSRF token is sent on every request."""
    client = TestClient(app)
    csrf = onboarded(client, outbox, f"{username}@example.com", username)["csrf"]
    client.headers["X-CSRF-Token"] = csrf
    return client


def make_moderator(username: str) -> None:
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.core.database import get_engine
    from app.modules.profiles.models import Profile

    with Session(get_engine()) as db:
        db.scalar(select(Profile).where(Profile.username == username)).user.role = "moderator"
        db.commit()


def reputation_of(username: str) -> tuple[int, int]:
    """The stored total and the sum of events: they must always agree."""
    from sqlalchemy import func, select
    from sqlalchemy.orm import Session

    from app.core.database import get_engine
    from app.modules.profiles.models import Profile
    from app.modules.reputation.models import ReputationEvent, UserReputation

    with Session(get_engine()) as db:
        user_id = db.scalar(select(Profile.user_id).where(Profile.username == username))
        stored = db.scalar(select(UserReputation.total).where(UserReputation.user_id == user_id))
        summed = db.scalar(
            select(func.coalesce(func.sum(ReputationEvent.points), 0)).where(
                ReputationEvent.user_id == user_id
            )
        )
        return stored or 0, summed


def give_reputation(username: str, points: int) -> None:
    """Grant points through a real event, so totals and events stay consistent."""
    import uuid

    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.core.database import get_engine
    from app.modules.profiles.models import Profile
    from app.modules.reputation.models import ReputationEvent, UserReputation

    with Session(get_engine()) as db:
        user_id = db.scalar(select(Profile.user_id).where(Profile.username == username))
        db.add(
            ReputationEvent(
                user_id=user_id,
                kind="test_grant",
                points=points,
                source_type="test",
                source_id=uuid.uuid4(),
            )
        )
        row = db.get(UserReputation, user_id)
        if row is None:
            db.add(UserReputation(user_id=user_id, total=points))
        else:
            row.total += points
        db.commit()
