"""Appealing moderation decisions, and the log of every decision (docs/ROADMAP.md, stage 8)."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_engine
from app.main import create_app
from app.modules.moderation.models import ModerationAction
from app.modules.profiles.models import Profile
from tests.helpers import PASSWORD, make_moderator, member, reputation_of

pytestmark = pytest.mark.usefixtures("db_tables")

REASON = "I think this was a mistake: it was on topic."


@pytest.fixture
def app(database):
    return create_app()


def make_admin(username: str) -> None:
    with Session(get_engine()) as db:
        db.scalar(select(Profile).where(Profile.username == username)).user.role = "admin"
        db.commit()


def remove_by_report(reporter: TestClient, mod: TestClient, target_type: str, target_id: str):
    reporter.post(
        "/api/v1/reports",
        json={"target_type": target_type, "target_id": target_id, "reason": "spam"},
    )
    rid = mod.get("/api/v1/moderation/reports").json()[0]["id"]
    done = mod.post(
        f"/api/v1/moderation/reports/{rid}/resolve", json={"action": "remove", "note": "Spam"}
    )
    assert done.status_code == 204, done.text


def notices(client: TestClient) -> list[dict]:
    return client.get("/api/v1/notifications").json()["items"]


def test_appeal_a_removed_post_and_overturn_it(app, outbox) -> None:
    ada, bea, mod1, mod2 = (member(app, outbox, n) for n in ("ada", "bea", "mod1", "mod2"))
    make_moderator("mod1")
    make_moderator("mod2")
    pid = ada.post("/api/v1/posts", json={"body": "A fair point about entropy"}).json()["id"]
    remove_by_report(bea, mod1, "post", pid)

    # Ada is told, without the moderator being named.
    [notice] = notices(ada)
    assert notice["kind"] == "content_removed" and notice["actor"] is None
    assert notice["target_type"] == "post" and notice["read"] is False
    action_id = notice["action_id"]

    decision = ada.get(f"/api/v1/decisions/{action_id}").json()
    assert decision["action"] == "remove" and decision["can_appeal"] is True
    assert decision["excerpt"] == "A fair point about entropy"
    assert decision["note"] == "Spam" and decision["appeal"] is None
    assert "mod1" not in str(decision)
    assert bea.get(f"/api/v1/decisions/{action_id}").status_code == 404  # Only Ada's to see.

    short = ada.post(f"/api/v1/decisions/{action_id}/appeal", json={"reason": "no"})
    assert short.status_code == 422
    filed = ada.post(f"/api/v1/decisions/{action_id}/appeal", json={"reason": REASON})
    assert filed.status_code == 201
    assert filed.json()["can_appeal"] is False and filed.json()["appeal"]["status"] == "open"
    again = ada.post(f"/api/v1/decisions/{action_id}/appeal", json={"reason": REASON})
    assert again.status_code == 409

    # The moderator who decided can't review it; another one can.
    assert ada.get("/api/v1/moderation/appeals").status_code == 403
    [item] = mod1.get("/api/v1/moderation/appeals").json()
    assert item["own_decision"] is True and item["appellant"] == "ada"
    assert item["decided_by"] == "mod1" and item["reason"] == REASON
    url = f"/api/v1/moderation/appeals/{item['id']}/decide"
    refused = mod1.post(url, json={"outcome": "overturned"})
    assert refused.status_code == 403 and refused.json()["error"]["code"] == "own_decision"
    assert mod2.get("/api/v1/moderation/appeals").json()[0]["own_decision"] is False
    decided = mod2.post(url, json={"outcome": "overturned", "note": "It was on topic."})
    assert decided.status_code == 204
    assert mod2.post(url, json={"outcome": "upheld"}).status_code == 404
    assert mod2.get("/api/v1/moderation/appeals").json() == []

    assert TestClient(app).get(f"/api/v1/posts/{pid}").json()["body"] == (
        "A fair point about entropy"
    )
    assert notices(ada)[0]["kind"] == "appeal_overturned"
    outcome = ada.get(f"/api/v1/decisions/{action_id}").json()["appeal"]
    assert outcome["status"] == "overturned" and outcome["decision_note"] == "It was on topic."

    # Both steps are in the log, newest first.
    log = mod1.get("/api/v1/moderation/log").json()
    assert [e["action"] for e in log["items"]] == ["restore", "remove"]
    restore, remove = log["items"]
    assert restore["moderator"] == "mod2" and restore["note"] == "It was on topic."
    assert remove["moderator"] == "mod1" and remove["report_reason"] == "spam"
    assert remove["appeal"]["status"] == "overturned" and remove["target_type"] == "post"
    assert remove["target_summary"] == "A fair point about entropy"
    assert log["next_cursor"] is None
    assert ada.get("/api/v1/moderation/log").status_code == 403


def test_upheld_appeal_keeps_the_decision(app, outbox) -> None:
    ada, bea, mod1, mod2 = (member(app, outbox, n) for n in ("ada", "bea", "mod1", "mod2"))
    make_moderator("mod1")
    make_moderator("mod2")
    qid = bea.post("/api/v1/questions", json={"title": "Why is the sky blue?", "body": "?"}).json()[
        "id"
    ]
    aid = ada.post(f"/api/v1/questions/{qid}/answers", json={"body": "Buy my book"}).json()["id"]
    remove_by_report(bea, mod1, "answer", aid)
    action_id = notices(ada)[0]["action_id"]
    ada.post(f"/api/v1/decisions/{action_id}/appeal", json={"reason": REASON})
    appeal_id = mod2.get("/api/v1/moderation/appeals").json()[0]["id"]
    upheld = mod2.post(f"/api/v1/moderation/appeals/{appeal_id}/decide", json={"outcome": "upheld"})
    assert upheld.status_code == 204

    assert notices(ada)[0]["kind"] == "appeal_upheld"
    question = TestClient(app).get(f"/api/v1/questions/{qid}").json()
    assert question["answer_count"] == 0
    decision = ada.get(f"/api/v1/decisions/{action_id}").json()
    assert decision["appeal"]["status"] == "upheld" and decision["can_appeal"] is False
    assert [e["action"] for e in mod1.get("/api/v1/moderation/log").json()["items"]] == ["remove"]


def test_overturning_gives_an_answer_back_its_reputation(app, outbox) -> None:
    ada, bea, cal, mod1, mod2 = (
        member(app, outbox, n) for n in ("ada", "bea", "cal", "mod1", "mod2")
    )
    make_moderator("mod1")
    make_moderator("mod2")
    qid = bea.post("/api/v1/questions", json={"title": "What is a photon?", "body": "?"}).json()[
        "id"
    ]
    aid = ada.post(f"/api/v1/questions/{qid}/answers", json={"body": "A quantum of light"}).json()[
        "id"
    ]
    cal.put(f"/api/v1/answers/{aid}/vote", json={"value": 1})
    assert reputation_of("ada") == (5, 5)

    remove_by_report(bea, mod1, "answer", aid)
    assert reputation_of("ada") == (0, 0)
    action_id = notices(ada)[0]["action_id"]
    ada.post(f"/api/v1/decisions/{action_id}/appeal", json={"reason": REASON})
    appeal_id = mod2.get("/api/v1/moderation/appeals").json()[0]["id"]
    mod2.post(f"/api/v1/moderation/appeals/{appeal_id}/decide", json={"outcome": "overturned"})

    assert reputation_of("ada") == (5, 5)
    question = TestClient(app).get(f"/api/v1/questions/{qid}").json()
    assert question["answer_count"] == 1
    assert question["answers"][0]["score"] == 1


def test_a_suspended_member_appeals_with_their_password(app, outbox) -> None:
    ada, bea, mod1, mod2 = (member(app, outbox, n) for n in ("ada", "bea", "mod1", "mod2"))
    make_moderator("mod1")
    make_moderator("mod2")
    bea.post("/api/v1/reports", json={"target_type": "user", "username": "ada", "reason": "spam"})
    rid = mod1.get("/api/v1/moderation/reports").json()[0]["id"]
    mod1.post(f"/api/v1/moderation/reports/{rid}/resolve", json={"action": "suspend"})

    login = {"email": "ada@example.com", "password": PASSWORD}
    refused = TestClient(app).post("/api/v1/auth/login", json=login)
    assert refused.status_code == 403 and "appeal" in refused.json()["error"]["message"]

    signed_out = TestClient(app)
    appeal = {"email": "ADA@example.com", "password": PASSWORD, "reason": REASON}
    wrong = signed_out.post("/api/v1/appeals/suspension", json={**appeal, "password": "nope"})
    assert wrong.status_code == 401
    # Bea's own password, but Bea isn't suspended.
    not_suspended = {**appeal, "email": "bea@example.com"}
    assert signed_out.post("/api/v1/appeals/suspension", json=not_suspended).status_code == 409
    assert signed_out.post("/api/v1/appeals/suspension", json=appeal).status_code == 202
    assert signed_out.post("/api/v1/appeals/suspension", json=appeal).status_code == 409

    [item] = mod2.get("/api/v1/moderation/appeals").json()
    assert item["decision"]["action"] == "suspend" and item["decision"]["target_type"] == "user"
    mod2.post(f"/api/v1/moderation/appeals/{item['id']}/decide", json={"outcome": "overturned"})
    back = TestClient(app).post("/api/v1/auth/login", json=login)
    assert back.status_code == 200
    assert notices(TestClient(app, cookies=back.cookies))[0]["kind"] == "appeal_overturned"
    actions = [e["action"] for e in mod1.get("/api/v1/moderation/log").json()["items"]]
    assert actions == ["unsuspend", "suspend"]


def test_an_admin_reviews_their_own_decision_only_when_no_one_else_can(app, outbox) -> None:
    ada, bea, boss = (member(app, outbox, n) for n in ("ada", "bea", "boss"))
    make_admin("boss")
    pid = ada.post("/api/v1/posts", json={"body": "Hello there"}).json()["id"]
    remove_by_report(bea, boss, "post", pid)
    action_id = notices(ada)[0]["action_id"]
    ada.post(f"/api/v1/decisions/{action_id}/appeal", json={"reason": REASON})
    appeal_id = boss.get("/api/v1/moderation/appeals").json()[0]["id"]
    url = f"/api/v1/moderation/appeals/{appeal_id}/decide"

    mod = member(app, outbox, "mod")
    make_moderator("mod")
    assert boss.post(url, json={"outcome": "upheld"}).status_code == 403
    with Session(get_engine()) as db:
        db.scalar(select(Profile).where(Profile.username == "mod")).user.role = "member"
        db.commit()
    assert boss.post(url, json={"outcome": "upheld"}).status_code == 204
    assert mod.get("/api/v1/moderation/appeals").status_code == 403


def test_only_decisions_still_in_force_can_be_appealed(app, outbox) -> None:
    ada, bea, mod = (member(app, outbox, n) for n in ("ada", "bea", "mod"))
    make_moderator("mod")
    pid = ada.post("/api/v1/posts", json={"body": "Fine"}).json()["id"]
    bea.post("/api/v1/reports", json={"target_type": "post", "target_id": pid, "reason": "spam"})
    rid = mod.get("/api/v1/moderation/reports").json()[0]["id"]
    mod.post(f"/api/v1/moderation/reports/{rid}/resolve", json={"action": "dismiss"})
    dismissed = mod.get("/api/v1/moderation/log").json()["items"][0]
    assert dismissed["action"] == "dismiss"
    assert ada.get(f"/api/v1/decisions/{dismissed['id']}").status_code == 404
    missing = uuid.uuid4()
    assert ada.post(f"/api/v1/decisions/{missing}/appeal", json={"reason": REASON}).status_code == (
        404
    )
    signed_out = TestClient(app)
    appeal = {"email": "ada@example.com", "password": PASSWORD, "reason": REASON}
    assert signed_out.post("/api/v1/appeals/suspension", json=appeal).status_code == 409


def test_the_log_pages_through_every_decision(app, outbox) -> None:
    mod = member(app, outbox, "mod")
    make_moderator("mod")
    with Session(get_engine()) as db:
        mod_id = db.scalar(select(Profile.user_id).where(Profile.username == "mod"))
        db.add_all(
            ModerationAction(
                moderator_id=mod_id,
                target_type="post",
                target_id=uuid.uuid4(),
                action="dismiss" if i % 2 else "remove",
            )
            for i in range(51)
        )
        db.commit()
    first = mod.get("/api/v1/moderation/log").json()
    assert len(first["items"]) == 50 and first["next_cursor"]
    second = mod.get(f"/api/v1/moderation/log?cursor={first['next_cursor']}").json()
    assert len(second["items"]) == 1 and second["next_cursor"] is None
    ids = {e["id"] for e in first["items"]} | {e["id"] for e in second["items"]}
    assert len(ids) == 51
    removals = mod.get("/api/v1/moderation/log?action=remove").json()["items"]
    assert len(removals) == 26 and {e["action"] for e in removals} == {"remove"}
    assert removals[0]["target_summary"] is None  # The post doesn't exist.
