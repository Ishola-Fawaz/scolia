"""A community's own moderators: its rules, who moderates it, and removing what's posted in it."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.helpers import give_reputation, make_moderator, member, reputation_of

pytestmark = pytest.mark.usefixtures("db_tables")


@pytest.fixture
def app(database):
    return create_app()


def physics(owner: TestClient, *members: TestClient) -> None:
    """Ada starts r/physics (it takes reputation), and the others join."""
    give_reputation("ada", 50)
    assert (
        owner.post("/api/v1/communities", json={"slug": "physics", "name": "Physics"}).status_code
        == 201
    )
    for client in members:
        client.put("/api/v1/communities/physics/membership")


def remove(client: TestClient, target_type: str, target_id: str, slug: str = "physics"):
    return client.post(
        f"/api/v1/communities/{slug}/removals",
        json={"target_type": target_type, "target_id": target_id, "note": "Off topic"},
    )


def test_the_creator_moderates_and_writes_the_rules(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    physics(ada, bea)
    assert ada.get("/api/v1/communities/physics").json()["rules"] == ""

    rules = "1. Be kind.\n2. Cite your sources."
    saved = ada.put("/api/v1/communities/physics/rules", json={"rules": f"  {rules}  "})
    assert saved.status_code == 200 and saved.json()["rules"] == rules
    assert TestClient(app).get("/api/v1/communities/physics").json()["rules"] == rules
    assert bea.put("/api/v1/communities/physics/rules", json={"rules": "Mine"}).status_code == 403
    too_long = ada.put("/api/v1/communities/physics/rules", json={"rules": "x" * 2001})
    assert too_long.status_code == 422
    assert TestClient(app).get("/api/v1/communities/physics/moderators").json() == [
        {"username": "ada", "display_name": None}
    ]


def test_moderators_appoint_and_stand_down_others(app, outbox) -> None:
    ada, bea, cal, mod = (member(app, outbox, n) for n in ("ada", "bea", "cal", "mod"))
    make_moderator("mod")
    physics(ada, bea)

    assert bea.put("/api/v1/communities/physics/moderators/ada").status_code == 403
    outsider = ada.put("/api/v1/communities/physics/moderators/cal")
    assert outsider.status_code == 404 and outsider.json()["error"]["code"] == "not_member"
    added = ada.put("/api/v1/communities/physics/moderators/BEA")
    assert [m["username"] for m in added.json()] == ["ada", "bea"]
    assert bea.get("/api/v1/communities/physics").json()["viewer"]["role"] == "moderator"

    # Bea, now a moderator, can stand Ada down; Scolia's moderators can manage any community.
    left = bea.delete("/api/v1/communities/physics/moderators/ada")
    assert [m["username"] for m in left.json()] == ["bea"]
    assert ada.put("/api/v1/communities/physics/rules", json={"rules": "x"}).status_code == 403
    assert mod.put("/api/v1/communities/physics/rules", json={"rules": "Be kind"}).status_code == (
        200
    )
    restored = mod.put("/api/v1/communities/physics/moderators/ada")
    assert [m["username"] for m in restored.json()] == ["ada", "bea"]

    log = mod.get("/api/v1/moderation/log").json()["items"]
    assert [(e["action"], e["moderator"], e["community"]) for e in log] == [
        ("add_moderator", "mod", "physics"),
        ("remove_moderator", "bea", "physics"),
        ("add_moderator", "ada", "physics"),
    ]
    assert log[0]["target_summary"] == "@ada"


def test_community_moderators_remove_what_is_posted_in_their_community(app, outbox) -> None:
    ada, bea, cal, mod = (member(app, outbox, n) for n in ("ada", "bea", "cal", "mod"))
    make_moderator("mod")
    physics(ada, bea, cal)
    inside = bea.post("/api/v1/posts", json={"body": "Buy my course", "community": "physics"})
    pid = inside.json()["id"]
    elsewhere = cal.post("/api/v1/posts", json={"body": "Outside physics"}).json()["id"]
    own = ada.post("/api/v1/posts", json={"body": "Ada's own", "community": "physics"}).json()["id"]
    comment = cal.post(f"/api/v1/posts/{own}/comments", json={"body": "spam link"}).json()["id"]

    # The viewer's menu offers "Remove" only where they can.
    feed = {p["id"]: p for p in ada.get("/api/v1/communities/physics/posts").json()["items"]}
    assert feed[pid]["viewer"]["moderate"] is True and feed[own]["viewer"]["moderate"] is False
    assert all(
        not p["viewer"]["moderate"] for p in cal.get("/api/v1/feed?tab=latest").json()["items"]
    )
    [shown] = ada.get(f"/api/v1/posts/{own}/comments").json()
    assert shown["moderate"] is True
    assert cal.get(f"/api/v1/posts/{own}/comments").json()[0]["moderate"] is False

    assert remove(bea, "post", own).status_code == 403  # Not a moderator here.
    assert remove(ada, "post", elsewhere).status_code == 404  # Not in this community.
    assert remove(ada, "post", own).status_code == 422  # Their own: they delete it instead.
    assert remove(ada, "post", pid).status_code == 204
    assert remove(ada, "post", pid).status_code == 404  # Already removed.
    assert TestClient(app).get(f"/api/v1/posts/{pid}").json()["status"] == "removed"

    [notice] = bea.get("/api/v1/notifications").json()["items"]
    assert notice["kind"] == "content_removed" and notice["actor"] is None
    decision = bea.get(f"/api/v1/decisions/{notice['action_id']}").json()
    assert decision["community"] == "Physics" and decision["note"] == "Off topic"

    assert remove(ada, "comment", comment).status_code == 204
    assert TestClient(app).get(f"/api/v1/posts/{own}").json()["comment_count"] == 0

    # Scolia's moderators can remove from any community, as a member or not.
    other = cal.post("/api/v1/posts", json={"body": "Another", "community": "physics"}).json()["id"]
    assert remove(mod, "post", other).status_code == 204
    log = mod.get("/api/v1/moderation/log").json()["items"]
    assert [(e["action"], e["community"], e["moderator"]) for e in log] == [
        ("remove", "physics", "mod"),
        ("remove", "physics", "ada"),
        ("remove", "physics", "ada"),
    ]


def test_removing_an_answer_in_a_community_reverses_its_reputation(app, outbox) -> None:
    ada, bea, cal = (member(app, outbox, n) for n in ("ada", "bea", "cal"))
    physics(ada, bea, cal)
    qid = bea.post(
        "/api/v1/questions",
        json={"title": "Is light a wave?", "body": "Or a particle?", "community": "physics"},
    ).json()["id"]
    aid = cal.post(f"/api/v1/questions/{qid}/answers", json={"body": "Both, sort of."}).json()["id"]
    bea.put(f"/api/v1/answers/{aid}/vote", json={"value": 1})
    assert reputation_of("cal") == (5, 5)

    question = ada.get(f"/api/v1/questions/{qid}").json()
    assert question["viewer"]["moderate"] is True and question["answers"][0]["viewer"]["moderate"]
    assert remove(ada, "answer", aid).status_code == 204
    assert reputation_of("cal") == (0, 0)
    assert TestClient(app).get(f"/api/v1/questions/{qid}").json()["answer_count"] == 0
    assert remove(ada, "question", qid).status_code == 204
    assert TestClient(app).get(f"/api/v1/questions/{qid}").json()["status"] == "removed"


def test_appeals_against_a_community_removal_go_to_scolias_moderators(app, outbox) -> None:
    ada, bea, mod = (member(app, outbox, n) for n in ("ada", "bea", "mod"))
    make_moderator("mod")
    physics(ada, bea)
    pid = bea.post("/api/v1/posts", json={"body": "On topic", "community": "physics"}).json()["id"]
    remove(ada, "post", pid)
    action_id = bea.get("/api/v1/notifications").json()["items"][0]["action_id"]
    reason = {"reason": "This is about physics, I promise."}
    assert bea.post(f"/api/v1/decisions/{action_id}/appeal", json=reason).status_code == 201

    assert ada.get("/api/v1/moderation/appeals").status_code == 403
    [item] = mod.get("/api/v1/moderation/appeals").json()
    assert item["decided_by"] == "ada" and item["decision"]["community"] == "Physics"
    decide = mod.post(
        f"/api/v1/moderation/appeals/{item['id']}/decide", json={"outcome": "overturned"}
    )
    assert decide.status_code == 204
    assert TestClient(app).get(f"/api/v1/posts/{pid}").json()["status"] == "published"
