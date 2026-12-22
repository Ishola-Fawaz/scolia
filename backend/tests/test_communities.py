import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.helpers import give_reputation, make_moderator, member

pytestmark = pytest.mark.usefixtures("db_tables")


@pytest.fixture
def app(database):
    return create_app()


def start(client: TestClient, slug: str = "physics", name: str = "Physics"):
    return client.post("/api/v1/communities", json={"slug": slug, "name": name})


def test_starting_a_community_needs_reputation(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    denied = start(ada)
    assert denied.status_code == 403 and denied.json()["error"]["code"] == "not_enough_reputation"

    give_reputation("ada", 50)
    created = start(ada)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["member_count"] == 1 and body["symbol"] == "P"
    assert body["viewer"] == {"member": True, "role": "moderator"}
    assert start(ada).status_code == 409


@pytest.mark.parametrize("slug", ["ab", "-physics", "physics-", "Phys ics", "a--b", "new"])
def test_community_slug_rules(app, outbox, slug: str) -> None:
    mod = member(app, outbox, "mod")
    make_moderator("mod")
    assert start(mod, slug=slug).status_code == 422


def test_join_leave_and_counts(app, outbox) -> None:
    mod, bea = member(app, outbox, "mod"), member(app, outbox, "bea")
    make_moderator("mod")
    start(mod)
    assert TestClient(app).put("/api/v1/communities/physics/membership").status_code == 401

    joined = bea.put("/api/v1/communities/physics/membership").json()
    assert joined["member_count"] == 2 and joined["viewer"]["member"] is True
    assert bea.put("/api/v1/communities/physics/membership").json()["member_count"] == 2
    assert [c["slug"] for c in bea.get("/api/v1/communities?mine=true").json()] == ["physics"]

    left = bea.delete("/api/v1/communities/physics/membership").json()
    assert left["member_count"] == 1 and left["viewer"] == {"member": False, "role": None}
    assert bea.delete("/api/v1/communities/physics/membership").json()["member_count"] == 1
    assert bea.get("/api/v1/communities?mine=true").json() == []
    assert bea.get("/api/v1/communities/nowhere").status_code == 404


def test_search_communities(app, outbox) -> None:
    mod = member(app, outbox, "mod")
    make_moderator("mod")
    start(mod)
    start(mod, "history", "History")
    found = TestClient(app).get("/api/v1/communities", params={"q": "hist"}).json()
    assert [c["slug"] for c in found] == ["history"]
    assert TestClient(app).get("/api/v1/communities", params={"q": "%"}).json() == []


def test_posting_into_a_community_needs_membership(app, outbox) -> None:
    mod, bea = member(app, outbox, "mod"), member(app, outbox, "bea")
    make_moderator("mod")
    start(mod)
    body = {"body": "Why is the sky blue?", "community": "physics"}
    assert bea.post("/api/v1/posts", json=body).status_code == 403
    bea.put("/api/v1/communities/physics/membership")
    created = bea.post("/api/v1/posts", json=body).json()
    assert created["community"] == {"slug": "physics", "name": "Physics", "symbol": "P"}
    bea.post("/api/v1/posts", json={"body": "Not in a community"})

    page = TestClient(app).get("/api/v1/communities/physics/posts").json()
    assert [p["body"] for p in page["items"]] == ["Why is the sky blue?"]
    missing = {"body": "x", "community": "nowhere"}
    assert bea.post("/api/v1/posts", json=missing).status_code == 404
