import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_engine
from app.main import create_app
from app.modules.notifications.models import Notification
from app.modules.notifications.service import notify
from app.modules.profiles.models import Profile
from tests.helpers import member, onboarded, signed_up

pytestmark = pytest.mark.usefixtures("db_tables")

QUESTION = {"title": "Why is the sky blue at noon?", "body": "I'd like to understand it."}


@pytest.fixture
def app(database):
    return create_app()


def items(client: TestClient) -> list[dict]:
    response = client.get("/api/v1/notifications")
    assert response.status_code == 200, response.text
    return response.json()["items"]


def kinds(client: TestClient) -> list[tuple[str, str]]:
    return [(n["kind"], n["actor"]["username"]) for n in items(client)]


def has_new(client: TestClient) -> bool:
    return client.get("/api/v1/notifications/status").json()["new"]


def user_id(username: str) -> uuid.UUID:
    with Session(get_engine()) as db:
        return db.scalar(select(Profile.user_id).where(Profile.username == username))


def test_replies_answers_acceptance_and_follows(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    assert has_new(ada) is False and items(ada) == []

    pid = ada.post("/api/v1/posts", json={"body": "A post"}).json()["id"]
    body = "**Nice** & clear\n\nSecond line"
    reply = bea.post(f"/api/v1/posts/{pid}/comments", json={"body": body}).json()
    ada.post(f"/api/v1/posts/{pid}/comments", json={"body": "Thanks", "parent_id": reply["id"]})
    qid = ada.post("/api/v1/questions", json=QUESTION).json()["id"]
    aid = bea.post(f"/api/v1/questions/{qid}/answers", json={"body": "Scattering."}).json()["id"]
    ada.put(f"/api/v1/questions/{qid}/accepted", json={"answer_id": aid})
    bea.post("/api/v1/profiles/ada/follow")

    assert has_new(ada) and has_new(bea)
    found = items(ada)
    assert [(n["kind"], n["actor"]["username"]) for n in found] == [
        ("follow", "bea"),
        ("answer", "bea"),
        ("post_reply", "bea"),
    ]
    follow, answered, replied = found
    assert follow["post_id"] is None and follow["excerpt"] is None
    assert answered["question_id"] == qid and answered["answer_id"] == aid
    assert answered["excerpt"] == QUESTION["title"]
    assert replied["post_id"] == pid and replied["comment_id"] == reply["id"]
    assert replied["excerpt"] == "Nice & clear Second line"  # plain text, not Markdown
    assert not any(n["read"] for n in found)
    assert kinds(bea) == [("answer_accepted", "ada"), ("comment_reply", "ada")]


def test_your_own_actions_never_notify_you(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    pid = ada.post("/api/v1/posts", json={"body": "A post"}).json()["id"]
    ada.post(f"/api/v1/posts/{pid}/comments", json={"body": "Replying to myself"})
    qid = ada.post("/api/v1/questions", json=QUESTION).json()["id"]
    aid = ada.post(f"/api/v1/questions/{qid}/answers", json={"body": "Mine."}).json()["id"]
    ada.put(f"/api/v1/questions/{qid}/accepted", json={"answer_id": aid})
    assert items(ada) == [] and has_new(ada) is False


def test_reading_clears_the_dot_but_not_what_arrived_later(app, outbox) -> None:
    ada, bea, cyd = (member(app, outbox, name) for name in ("ada", "bea", "cyd"))
    bea.post("/api/v1/profiles/ada/follow")
    shown = items(ada)
    cyd.post("/api/v1/profiles/ada/follow")  # arrives after ada loaded the list

    read = ada.post("/api/v1/notifications/read", json={"up_to": shown[0]["created_at"]})
    assert read.status_code == 204
    assert has_new(ada) is True
    assert [(n["actor"]["username"], n["read"]) for n in items(ada)] == [
        ("cyd", False),
        ("bea", True),
    ]
    ada.post("/api/v1/notifications/read", json={"up_to": items(ada)[0]["created_at"]})
    assert has_new(ada) is False

    no_csrf = ada.post(
        "/api/v1/notifications/read",
        json={"up_to": shown[0]["created_at"]},
        headers={"X-CSRF-Token": "wrong"},
    )
    assert no_csrf.status_code == 403


def test_deleted_content_takes_its_notifications_with_it(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    pid = ada.post("/api/v1/posts", json={"body": "A post"}).json()["id"]
    reply = bea.post(f"/api/v1/posts/{pid}/comments", json={"body": "Hello"}).json()
    qid = ada.post("/api/v1/questions", json=QUESTION).json()["id"]
    aid = bea.post(f"/api/v1/questions/{qid}/answers", json={"body": "An answer."}).json()["id"]
    assert len(items(ada)) == 2

    assert bea.delete(f"/api/v1/comments/{reply['id']}").status_code == 204
    assert bea.delete(f"/api/v1/answers/{aid}").status_code == 204
    assert items(ada) == [] and has_new(ada) is False


def test_blocking_removes_notifications_and_stops_new_ones(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    bea.post("/api/v1/profiles/ada/follow")
    ada.post("/api/v1/profiles/bea/follow")
    assert len(items(ada)) == 1 and len(items(bea)) == 1

    ada.post("/api/v1/profiles/bea/block")
    assert items(ada) == [] and items(bea) == []
    ada.delete("/api/v1/profiles/bea/block")
    assert items(ada) == []  # unblocking doesn't bring them back

    # While blocked, nothing new is recorded, whatever the cause.
    ada.post("/api/v1/profiles/bea/block")
    with Session(get_engine()) as db:
        notify(db, recipient_id=user_id("ada"), actor_id=user_id("bea"), kind="follow")
        db.commit()
        assert db.scalar(select(Notification.id)) is None


def test_replies_on_a_post_you_cant_see_stay_hidden(app, outbox) -> None:
    ada, bea, cyd = (member(app, outbox, name) for name in ("ada", "bea", "cyd"))
    pid = ada.post("/api/v1/posts", json={"body": "Ada's post"}).json()["id"]
    cid = cyd.post(f"/api/v1/posts/{pid}/comments", json={"body": "Cyd's reply"}).json()["id"]
    ada.post("/api/v1/profiles/cyd/block")
    bea.post(f"/api/v1/posts/{pid}/comments", json={"body": "Private-ish", "parent_id": cid})
    assert items(cyd) == [] and has_new(cyd) is False
    ada.delete("/api/v1/profiles/cyd/block")
    assert kinds(cyd) == [("comment_reply", "bea")]


def test_following_again_soon_and_accepting_again_are_told_once(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    for _ in range(2):
        bea.post("/api/v1/profiles/ada/follow")
        bea.delete("/api/v1/profiles/ada/follow")
    bea.post("/api/v1/profiles/ada/follow")
    assert kinds(ada) == [("follow", "bea")]

    qid = ada.post("/api/v1/questions", json=QUESTION).json()["id"]
    aid = bea.post(f"/api/v1/questions/{qid}/answers", json={"body": "An answer."}).json()["id"]
    accepted = f"/api/v1/questions/{qid}/accepted"
    ada.put(accepted, json={"answer_id": aid})
    ada.delete(accepted)
    ada.put(accepted, json={"answer_id": aid})
    assert kinds(bea) == [("answer_accepted", "ada")]


def test_preferences_turn_kinds_off(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    every = {"replies": True, "answers": True, "accepted": True, "follows": True}
    assert ada.get("/api/v1/notifications/preferences").json() == every

    quiet = {**every, "follows": False}
    response = ada.put("/api/v1/notifications/preferences", json=quiet)
    assert response.status_code == 200 and response.json() == quiet
    assert ada.get("/api/v1/notifications/preferences").json() == quiet

    bea.post("/api/v1/profiles/ada/follow")
    pid = ada.post("/api/v1/posts", json={"body": "A post"}).json()["id"]
    bea.post(f"/api/v1/posts/{pid}/comments", json={"body": "Hello"})
    assert kinds(ada) == [("post_reply", "bea")]


def test_only_members_have_notifications(app, outbox) -> None:
    signed_out = TestClient(app)
    assert signed_out.get("/api/v1/notifications/status").status_code == 401
    assert signed_out.get("/api/v1/notifications").status_code == 401

    no_profile = TestClient(app)
    signed_up(no_profile, outbox, "new@example.com")
    response = no_profile.get("/api/v1/notifications/status")
    assert response.status_code == 403 and response.json()["error"]["code"] == "profile_required"


def test_long_lists_continue_with_a_cursor(app, outbox) -> None:
    onboarded(TestClient(app), outbox, "bea@example.com", "bea")
    ada = member(app, outbox, "ada")
    with Session(get_engine()) as db:
        db.add_all(
            Notification(recipient_id=user_id("ada"), actor_id=user_id("bea"), kind="follow")
            for _ in range(25)
        )
        db.commit()

    first = ada.get("/api/v1/notifications").json()
    assert len(first["items"]) == 20 and first["next_cursor"]
    second = ada.get(f"/api/v1/notifications?cursor={first['next_cursor']}").json()
    assert len(second["items"]) == 5 and second["next_cursor"] is None
    seen = [n["id"] for n in first["items"] + second["items"]]
    assert len(set(seen)) == 25
    assert ada.get("/api/v1/notifications?cursor=nonsense").status_code == 400
