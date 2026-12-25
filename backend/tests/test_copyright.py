"""Copyright notices, takedowns, counter-notices and strikes (ARCHITECTURE.md 10.3)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_engine
from app.main import create_app
from tests import samples
from tests.helpers import make_moderator, member
from tests.test_resources import share, upload

pytestmark = pytest.mark.usefixtures("db_tables")


@pytest.fixture
def app(database):
    return create_app()


def make_admin(username: str) -> None:
    from app.modules.profiles.models import Profile

    with Session(get_engine()) as db:
        db.scalar(select(Profile).where(Profile.username == username)).user.role = "admin"
        db.commit()


def notice(client: TestClient, resource_id: str, **fields):
    body = {
        "resource": f"https://scolia.example/r/{resource_id}",
        "claimant_name": "Rae Holder",
        "claimant_email": "Rights@Publisher.example",
        "relationship": "agent",
        "work": "Chapter 4 of Engineering Thermodynamics, 9th edition",
        "good_faith": True,
        "accurate": True,
        "signature": "Rae Holder",
        **fields,
    }
    return client.post("/api/v1/copyright-notices", json=body)


def handle(admin: TestClient, notice_id: str, action: str, note: str = ""):
    return admin.post(f"/api/v1/copyright/notices/{notice_id}/{action}", json={"note": note})


def test_a_takedown_blocks_the_file_and_tells_the_uploader(app, outbox, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "copyright_email", "copyright@scolia.example")
    ada, boss, mod = (member(app, outbox, name) for name in ("ada", "boss", "mod"))
    make_admin("boss")
    make_moderator("mod")
    resource = share(ada).json()

    visitor = TestClient(app)
    sent = notice(visitor, resource["id"])
    assert sent.status_code == 201
    reference = sent.json()["reference"]
    assert notice(visitor, resource["id"]).json()["reference"] == reference  # same notice
    assert outbox[-1]["to"] == "copyright@scolia.example" and reference in outbox[-1]["subject"]
    unconfirmed = notice(visitor, resource["id"], accurate=False)
    assert unconfirmed.status_code == 422 and "accurate" in unconfirmed.json()["error"]["fields"]
    missing = notice(visitor, "00000000-0000-0000-0000-000000000000")
    assert missing.status_code == 422 and "resource" in missing.json()["error"]["fields"]

    assert mod.get("/api/v1/copyright/notices").status_code == 403  # admins only
    [listed] = boss.get("/api/v1/copyright/notices").json()
    assert listed["reference"] == reference and listed["status"] == "open"
    assert listed["claimant_email"] == "rights@publisher.example"
    assert listed["resource"]["uploader"] == "ada" and listed["resource"]["uploader_strikes"] == 0

    assert handle(boss, listed["id"], "takedown", "Copied textbook chapter").status_code == 204
    assert handle(boss, listed["id"], "takedown").status_code == 409
    assert visitor.get(f"/api/v1/resources/{resource['id']}").status_code == 404
    assert outbox[-1]["to"] == "rights@publisher.example" and "removed" in outbox[-1]["body"]

    told = ada.get("/api/v1/notifications").json()["items"][0]
    assert told["kind"] == "copyright_removed" and told["actor"] is None
    decision = ada.get(f"/api/v1/decisions/{told['action_id']}").json()
    assert decision["action"] == "takedown" and decision["can_appeal"] is False
    assert decision["copyright"] == {
        "claimant": "Rae Holder",
        "work": "Chapter 4 of Engineering Thermodynamics, 9th edition",
        "counter_notice": None,
        "restored": False,
        "can_counter": True,
    }
    appealed = ada.post(
        f"/api/v1/decisions/{told['action_id']}/appeal", json={"reason": "It's my own notes."}
    )
    assert appealed.status_code == 409  # a counter-notice instead

    again = upload(ada, samples.pdf())
    assert again.status_code == 422 and again.json()["error"]["code"] == "copyright_blocked"
    log = mod.get("/api/v1/moderation/log").json()["items"]
    assert log[0]["action"] == "takedown"


def test_a_counter_notice_reaches_the_rights_holder_and_the_resource_can_return(
    app, outbox
) -> None:
    ada, boss = member(app, outbox, "ada"), member(app, outbox, "boss")
    make_admin("boss")
    resource = share(ada).json()
    notice(TestClient(app), resource["id"])
    notice_id = boss.get("/api/v1/copyright/notices").json()[0]["id"]
    handle(boss, notice_id, "takedown")
    action_id = ada.get("/api/v1/notifications").json()["items"][0]["action_id"]

    counter = {
        "name": "Ada Okafor",
        "contact": "12 Campus Road, Ogbomoso",
        "statement": "These are my own lecture notes, not the textbook.",
        "good_faith": True,
        "consent": True,
    }
    sent = ada.post(f"/api/v1/decisions/{action_id}/counter-notice", json=counter)
    assert sent.status_code == 201
    assert sent.json()["copyright"]["counter_notice"] is not None
    assert sent.json()["copyright"]["can_counter"] is False
    assert outbox[-1]["to"] == "rights@publisher.example"
    assert "12 Campus Road" in outbox[-1]["body"] and "Ada Okafor" in outbox[-1]["body"]
    path = f"/api/v1/decisions/{action_id}/counter-notice"
    assert ada.post(path, json=counter).status_code == 409
    assert member(app, outbox, "bea").post(path, json=counter).status_code == 404

    listed = boss.get("/api/v1/copyright/notices").json()[0]
    assert listed["counter_notice"]["contact"] == "12 Campus Road, Ogbomoso"
    assert listed["resource"]["uploader_strikes"] == 1
    assert handle(boss, notice_id, "restore", "Counter-notice, no court action").status_code == 204
    assert TestClient(app).get(f"/api/v1/resources/{resource['id']}").status_code == 200
    assert ada.get("/api/v1/notifications").json()["items"][0]["kind"] == "copyright_restored"
    assert ada.get(f"/api/v1/decisions/{action_id}").json()["copyright"]["restored"] is True
    assert boss.get("/api/v1/copyright/notices").json()[0]["resource"]["uploader_strikes"] == 0
    assert upload(ada, samples.pdf()).status_code == 201  # no longer blocked


def test_rejected_notices_change_nothing(app, outbox) -> None:
    ada, boss = member(app, outbox, "ada"), member(app, outbox, "boss")
    make_admin("boss")
    resource = share(ada).json()
    notice(TestClient(app), resource["id"])
    notice_id = boss.get("/api/v1/copyright/notices").json()[0]["id"]
    assert handle(boss, notice_id, "reject", "No work identified").status_code == 204
    assert TestClient(app).get(f"/api/v1/resources/{resource['id']}").status_code == 200
    assert outbox[-1]["to"] == "rights@publisher.example"
    assert "No work identified" in outbox[-1]["body"]
    assert handle(boss, notice_id, "restore").status_code == 409


def test_repeat_infringers_lose_uploads_then_their_account(app, outbox) -> None:
    ada, boss = member(app, outbox, "ada"), member(app, outbox, "boss")
    make_admin("boss")
    shared = [share(ada, samples.pdf(text=f"Copied {n}")).json()["id"] for n in range(3)]

    def take_down(resource_id: str) -> None:
        notice(TestClient(app), resource_id)
        waiting = [n for n in boss.get("/api/v1/copyright/notices").json() if n["status"] == "open"]
        assert handle(boss, waiting[0]["id"], "takedown").status_code == 204

    take_down(shared[0])
    assert upload(ada, b"one strike", "a.txt").status_code == 201
    take_down(shared[1])
    assert upload(ada, b"two strikes", "b.txt").json()["error"]["code"] == "uploads_restricted"
    assert ada.get("/api/v1/auth/session").status_code == 200
    take_down(shared[2])  # shared before the second strike
    assert ada.get("/api/v1/auth/session").status_code == 401  # suspended and signed out
    log = boss.get("/api/v1/moderation/log").json()["items"]
    suspended = [e for e in log if e["action"] == "suspend"]
    assert len(suspended) == 1 and suspended[0]["note"] == "Repeated copyright notices."
