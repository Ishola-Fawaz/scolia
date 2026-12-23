import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.helpers import make_moderator, member

pytestmark = pytest.mark.usefixtures("db_tables")


@pytest.fixture
def app(database):
    return create_app()


def report(client: TestClient, **target) -> object:
    return client.post("/api/v1/reports", json={"reason": "spam", **target})


def test_report_and_remove_a_post(app, outbox) -> None:
    ada, bea, mod = (member(app, outbox, n) for n in ("ada", "bea", "mod"))
    make_moderator("mod")
    pid = ada.post("/api/v1/posts", json={"body": "Buy cheap essays"}).json()["id"]
    reply = ada.post(f"/api/v1/posts/{pid}/comments", json={"body": "kept in place"}).json()

    assert report(bea, target_type="post", target_id=pid).status_code == 202
    assert report(bea, target_type="post", target_id=pid).status_code == 202  # no duplicate
    assert report(mod, target_type="post", target_id=pid).status_code == 202

    assert bea.get("/api/v1/moderation/reports").status_code == 403
    queue = mod.get("/api/v1/moderation/reports").json()
    assert len(queue) == 2 and queue[0]["target_excerpt"] == "Buy cheap essays"
    assert queue[0]["open_reports_on_target"] == 2 and queue[0]["target_author"] == "ada"

    done = mod.post(
        f"/api/v1/moderation/reports/{queue[0]['id']}/resolve", json={"action": "remove"}
    )
    assert done.status_code == 204
    assert mod.get("/api/v1/moderation/reports").json() == []  # Both reports closed.

    removed = TestClient(app).get(f"/api/v1/posts/{pid}").json()
    assert removed["status"] == "removed" and removed["body"] == ""
    assert [p["id"] for p in TestClient(app).get("/api/v1/feed?tab=latest").json()["items"]] == []
    thread = TestClient(app).get(f"/api/v1/posts/{pid}/comments").json()
    assert thread[0]["id"] == reply["id"]  # Replies keep their place.
    assert ada.patch(f"/api/v1/posts/{pid}", json={"body": "back"}).status_code == 409


def test_report_validation(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    pid = ada.post("/api/v1/posts", json={"body": "mine"}).json()["id"]
    assert report(ada, target_type="post", target_id=pid).status_code == 422  # own content
    missing = "00000000-0000-0000-0000-000000000000"
    assert report(ada, target_type="post", target_id=missing).status_code == 404
    bad = ada.post("/api/v1/reports", json={"target_type": "post", "target_id": pid, "reason": "x"})
    assert bad.status_code == 422


def test_suspending_an_account_signs_it_out(app, outbox) -> None:
    ada, mod = member(app, outbox, "ada"), member(app, outbox, "mod")
    make_moderator("mod")
    assert report(mod, target_type="user", username="ADA").status_code == 202
    rid = mod.get("/api/v1/moderation/reports").json()[0]["id"]
    wrong = mod.post(f"/api/v1/moderation/reports/{rid}/resolve", json={"action": "remove"})
    assert wrong.status_code == 422
    assert (
        mod.post(
            f"/api/v1/moderation/reports/{rid}/resolve", json={"action": "suspend"}
        ).status_code
        == 204
    )
    assert ada.get("/api/v1/auth/session").status_code == 401
    assert TestClient(app).get("/api/v1/profiles/ada").status_code == 404


def test_dismissing_keeps_content(app, outbox) -> None:
    ada, bea, mod = (member(app, outbox, n) for n in ("ada", "bea", "mod"))
    make_moderator("mod")
    pid = ada.post("/api/v1/posts", json={"body": "A fair question"}).json()["id"]
    report(bea, target_type="post", target_id=pid)
    rid = mod.get("/api/v1/moderation/reports").json()[0]["id"]
    mod.post(f"/api/v1/moderation/reports/{rid}/resolve", json={"action": "dismiss"})
    assert TestClient(app).get(f"/api/v1/posts/{pid}").json()["status"] == "published"
    again = mod.post(f"/api/v1/moderation/reports/{rid}/resolve", json={"action": "remove"})
    assert again.status_code == 404


def test_an_underage_account_is_closed_and_erased(app, outbox) -> None:
    kid, bea, mod = (member(app, outbox, n) for n in ("kid", "bea", "mod"))
    make_moderator("mod")
    qid = kid.post("/api/v1/questions", json={"title": "Help with homework?", "body": "Please"})
    pid = kid.post("/api/v1/posts", json={"body": "I'm 12"}).json()["id"]

    # Only an account can be reported as under 16.
    post_report = bea.post(
        "/api/v1/reports", json={"target_type": "post", "target_id": pid, "reason": "underage"}
    )
    assert post_report.status_code == 422
    underage = {"target_type": "user", "username": "kid", "reason": "underage"}
    assert bea.post("/api/v1/reports", json=underage).status_code == 202
    [item] = mod.get("/api/v1/moderation/reports").json()
    assert item["reason"] == "underage" and item["target_type"] == "user"

    closed = mod.post(f"/api/v1/moderation/reports/{item['id']}/resolve", json={"action": "close"})
    assert closed.status_code == 204
    assert kid.get("/api/v1/auth/session").status_code == 401
    login = {"email": "kid@example.com", "password": "correct horse battery"}
    assert TestClient(app).post("/api/v1/auth/login", json=login).status_code == 401
    assert TestClient(app).get("/api/v1/profiles/kid").status_code == 404
    question = TestClient(app).get(f"/api/v1/questions/{qid.json()['id']}").json()
    assert question["author"]["deleted"] is True
    log = mod.get("/api/v1/moderation/log").json()["items"]
    assert log[0]["action"] == "close" and log[0]["report_reason"] == "underage"
    assert log[0]["target_summary"] == "Erased account"


def test_closing_is_only_for_underage_reports_about_members(app, outbox) -> None:
    ada, bea, mod, mod2 = (member(app, outbox, n) for n in ("ada", "bea", "mod", "mod2"))
    make_moderator("mod")
    make_moderator("mod2")
    bea.post("/api/v1/reports", json={"target_type": "user", "username": "ada", "reason": "spam"})
    rid = mod.get("/api/v1/moderation/reports").json()[0]["id"]
    wrong = mod.post(f"/api/v1/moderation/reports/{rid}/resolve", json={"action": "close"})
    assert wrong.status_code == 422
    mod.post(f"/api/v1/moderation/reports/{rid}/resolve", json={"action": "dismiss"})

    bea.post(
        "/api/v1/reports", json={"target_type": "user", "username": "mod2", "reason": "underage"}
    )
    rid = mod.get("/api/v1/moderation/reports").json()[0]["id"]
    refused = mod.post(f"/api/v1/moderation/reports/{rid}/resolve", json={"action": "close"})
    assert refused.status_code == 403
    assert TestClient(app).get("/api/v1/profiles/mod2").status_code == 200
