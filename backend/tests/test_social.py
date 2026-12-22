import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.helpers import member

pytestmark = pytest.mark.usefixtures("db_tables")


@pytest.fixture
def app(database):
    return create_app()


def test_follow_counts_and_viewer_state(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    assert ada.post("/api/v1/profiles/bea/follow").status_code == 204
    assert ada.post("/api/v1/profiles/bea/follow").status_code == 204  # Repeating is harmless.
    profile = ada.get("/api/v1/profiles/bea").json()
    assert profile["follower_count"] == 1 and profile["viewer"] == {
        "following": True,
        "blocked": False,
    }
    assert bea.get("/api/v1/profiles/bea").json()["viewer"] is None  # Your own profile.
    assert TestClient(app).get("/api/v1/profiles/bea").json()["viewer"] is None
    assert ada.delete("/api/v1/profiles/bea/follow").status_code == 204
    assert ada.get("/api/v1/profiles/bea").json()["follower_count"] == 0


def test_cannot_follow_yourself(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    assert ada.post("/api/v1/profiles/ada/follow").status_code == 422


def test_blocking_hides_both_ways_and_ends_follows(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    bea_post = bea.post("/api/v1/posts", json={"body": "bea's post"}).json()["id"]
    ada_post = ada.post("/api/v1/posts", json={"body": "ada's post"}).json()["id"]
    bea.post("/api/v1/profiles/ada/follow")

    assert ada.post("/api/v1/profiles/bea/block").status_code == 204
    assert ada.get("/api/v1/profiles/ada").json()["follower_count"] == 0

    def latest(client: TestClient) -> list[str]:
        return [
            p["author"]["username"] for p in client.get("/api/v1/feed?tab=latest").json()["items"]
        ]

    assert latest(ada) == ["ada"] and latest(bea) == ["bea"]
    assert ada.get(f"/api/v1/posts/{bea_post}").status_code == 404
    assert bea.get(f"/api/v1/posts/{ada_post}").status_code == 404
    assert bea.post(f"/api/v1/posts/{ada_post}/comments", json={"body": "hey"}).status_code == 404
    assert bea.put(f"/api/v1/posts/{ada_post}/reaction").status_code == 404
    assert bea.post("/api/v1/profiles/ada/follow").status_code == 404  # Looks like no account.
    assert bea.get("/api/v1/profiles/ada").status_code == 404
    assert ada.get("/api/v1/profiles/bea").json()["viewer"]["blocked"] is True

    assert ada.delete("/api/v1/profiles/bea/block").status_code == 204
    assert latest(ada) == ["ada", "bea"]


def test_blocked_replies_are_hidden_in_threads(app, outbox) -> None:
    ada, bea, cal = (member(app, outbox, n) for n in ("ada", "bea", "cal"))
    pid = cal.post("/api/v1/posts", json={"body": "cal's question"}).json()["id"]
    bea.post(f"/api/v1/posts/{pid}/comments", json={"body": "bea's reply"})
    ada.post("/api/v1/profiles/bea/block")
    comments = ada.get(f"/api/v1/posts/{pid}/comments").json()
    assert comments[0]["status"] == "hidden" and comments[0]["body"] == ""
    assert cal.get(f"/api/v1/posts/{pid}/comments").json()[0]["status"] == "published"


def test_profile_posts(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    ada.post("/api/v1/posts", json={"body": "mine"})
    items = TestClient(app).get("/api/v1/profiles/ada/posts").json()["items"]
    assert [p["body"] for p in items] == ["mine"]
