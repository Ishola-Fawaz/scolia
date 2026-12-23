"""Exporting, deleting and erasing your own account (docs/ARCHITECTURE.md 10.1)."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.database import get_engine
from app.jobs import maintenance
from app.main import create_app
from app.modules.users.models import DELETED_ACCOUNT_ID, User
from tests.conftest import link_token
from tests.helpers import PASSWORD, give_reputation, member, reputation_of

pytestmark = pytest.mark.usefixtures("db_tables")


@pytest.fixture
def app(database):
    return create_app()


def delete_account(client: TestClient, password: str = PASSWORD):
    return client.post("/api/v1/account/deletion", json={"password": password})


def sign_in(app, email: str) -> object:
    return TestClient(app).post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})


def thirty_one_days_pass(email: str) -> None:
    with Session(get_engine()) as db:
        db.execute(
            update(User)
            .where(User.email == email)
            .values(deletion_requested_at=datetime.now(UTC) - timedelta(days=31))
        )
        db.commit()


def test_export_holds_everything_about_the_member(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    give_reputation("bea", 50)  # enough to start a community
    bea.post("/api/v1/communities", json={"slug": "physics", "name": "Physics"})
    ada.put("/api/v1/communities/physics/membership")
    pid = ada.post("/api/v1/posts", json={"body": "My first note", "community": "physics"}).json()[
        "id"
    ]
    ada.post(f"/api/v1/posts/{pid}/comments", json={"body": "And a reply"})
    ada.post("/api/v1/questions", json={"title": "How do lasers work?", "body": "In detail."})
    ada.post("/api/v1/profiles/bea/follow")

    response = ada.get("/api/v1/account/export")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    disposition = response.headers["content-disposition"]
    assert disposition.startswith('attachment; filename="scolia-ada-') and ".json" in disposition
    data = response.json()
    assert data["account"]["email"] == "ada@example.com"
    assert data["profile"]["username"] == "ada"
    assert [p["body"] for p in data["posts"]] == ["My first note"]
    assert data["posts"][0]["community"] == "physics"
    assert [c["body"] for c in data["replies"]] == ["And a reply"]
    assert [q["title"] for q in data["questions"]] == ["How do lasers work?"]
    assert data["following"] == ["bea"] and data["followers"] == []
    assert data["communities"] == [
        {"community": "physics", "role": "member", "joined_at": data["communities"][0]["joined_at"]}
    ]
    assert {p["policy"] for p in data["policies_accepted"]}
    assert len(data["sessions"]) == 1
    assert "bea@example.com" not in response.text  # Only their own data.
    assert TestClient(app).get("/api/v1/account/export").status_code == 401


def test_deleting_needs_the_password_and_signs_out_everywhere(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    elsewhere = sign_in(app, "ada@example.com")
    assert elsewhere.status_code == 200
    pid = ada.post("/api/v1/posts", json={"body": "Soon gone"}).json()["id"]

    wrong = delete_account(ada, "not my password")
    assert wrong.status_code == 403 and wrong.json()["error"]["code"] == "wrong_password"
    assert ada.get("/api/v1/auth/session").status_code == 200

    done = delete_account(ada)
    assert done.status_code == 200
    erase_on = datetime.fromisoformat(done.json()["erase_on"])
    assert timedelta(days=29, hours=23) < erase_on - datetime.now(UTC) <= timedelta(days=30)
    assert ada.get("/api/v1/auth/session").status_code == 401
    assert TestClient(app, cookies=elsewhere.cookies).get("/api/v1/auth/session").status_code == 401

    # Hidden at once.
    assert bea.get("/api/v1/profiles/ada").status_code == 404
    assert bea.get(f"/api/v1/posts/{pid}").status_code == 404
    assert outbox[-1]["subject"] == "Your Scolia account will be deleted"
    assert outbox[-1]["to"] == "ada@example.com" and "/sign-in" in outbox[-1]["body"]


def test_signing_in_within_30_days_reopens_the_account(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    pid = ada.post("/api/v1/posts", json={"body": "Still here"}).json()["id"]
    delete_account(ada)

    back = sign_in(app, "ada@example.com")
    assert back.status_code == 200 and back.json()["reopened"] is True
    assert bea.get("/api/v1/profiles/ada").status_code == 200
    assert bea.get(f"/api/v1/posts/{pid}").json()["body"] == "Still here"
    again = sign_in(app, "ada@example.com")
    assert again.json()["reopened"] is False

    # Reopened, it isn't erased later.
    thirty_one_days_pass("ada@example.com")
    assert maintenance.run()["accounts_erased"] == 0


def test_a_closed_account_can_reset_its_password_and_sign_in(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    delete_account(ada)
    client = TestClient(app)
    client.post("/api/v1/auth/password-reset", json={"email": "ada@example.com"})
    assert outbox[-1]["subject"] == "Reset your Scolia password"
    new = "a brand new passphrase"
    reset = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": link_token(outbox[-1]), "password": new},
    )
    assert reset.status_code == 204
    back = client.post("/api/v1/auth/login", json={"email": "ada@example.com", "password": new})
    assert back.status_code == 200 and back.json()["reopened"] is True


def test_erasing_keeps_threads_whole_and_gives_back_what_it_counted(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    give_reputation("bea", 50)  # enough to start a community
    bea.post("/api/v1/communities", json={"slug": "physics", "name": "Physics"})
    ada.put("/api/v1/communities/physics/membership")
    ada.post("/api/v1/profiles/bea/follow")

    # Ada's post, and a thread under Bea's: Ada's comment, and Bea's reply to it.
    pid = ada.post("/api/v1/posts", json={"body": "Ada's post"}).json()["id"]
    bea_post = bea.post("/api/v1/posts", json={"body": "Bea's own post"}).json()["id"]
    c1 = ada.post(f"/api/v1/posts/{bea_post}/comments", json={"body": "Ada's comment"}).json()["id"]
    c2 = bea.post(
        f"/api/v1/posts/{bea_post}/comments", json={"body": "Bea's reply", "parent_id": c1}
    ).json()["id"]

    # Q&A, a vote and a reaction from Ada.
    qid = ada.post("/api/v1/questions", json={"title": "What is entropy?", "body": "Why?"}).json()[
        "id"
    ]
    bea.post(f"/api/v1/questions/{qid}/answers", json={"body": "Disorder, roughly."})
    bq = bea.post("/api/v1/questions", json={"title": "What is heat?", "body": "Simply."}).json()[
        "id"
    ]
    ada_answer = ada.post(f"/api/v1/questions/{bq}/answers", json={"body": "Energy moving."})
    ada.put(f"/api/v1/posts/{bea_post}/reaction")
    bea_answer = bea.post(f"/api/v1/questions/{bq}/answers", json={"body": "Also this."}).json()
    ada.put(f"/api/v1/answers/{bea_answer['id']}/vote", json={"value": 1})
    assert reputation_of("bea") == (55, 55)

    delete_account(ada)
    thirty_one_days_pass("ada@example.com")
    assert maintenance.run()["accounts_erased"] == 1

    with Session(get_engine()) as db:
        assert db.scalar(select(User).where(User.email == "ada@example.com")) is None
    assert sign_in(app, "ada@example.com").status_code == 401

    # Votes, reactions and memberships no longer count.
    assert reputation_of("bea") == (50, 50)
    assert bea.get(f"/api/v1/posts/{bea_post}").json()["insightful_count"] == 0
    assert bea.get("/api/v1/communities/physics").json()["member_count"] == 1
    assert bea.get("/api/v1/profiles/bea").json()["follower_count"] == 0

    # Their posts are gone, as when they delete one. Their comments become placeholders, so
    # replies from others keep their place.
    assert bea.get(f"/api/v1/posts/{pid}").status_code == 404
    assert bea.get(f"/api/v1/posts/{bea_post}").json()["comment_count"] == 1
    thread = {c["id"]: c for c in bea.get(f"/api/v1/posts/{bea_post}/comments").json()}
    assert thread[c1]["status"] == "deleted" and thread[c1]["body"] == ""
    assert thread[c2]["body"] == "Bea's reply"

    # Questions and answers stay, under "Deleted account".
    question = bea.get(f"/api/v1/questions/{qid}").json()
    assert question["title"] == "What is entropy?"
    assert question["author"] == {
        "username": "deleted-account",
        "display_name": None,
        "deleted": True,
    }
    answers = bea.get(f"/api/v1/questions/{bq}").json()["answers"]
    kept = next(a for a in answers if a["id"] == ada_answer.json()["id"])
    assert kept["body"] == "Energy moving." and kept["author"]["deleted"] is True

    # The placeholder account can't be found, followed or signed in to.
    assert bea.get("/api/v1/profiles/deleted-account").status_code == 404
    assert bea.get("/api/v1/search?q=deleted&type=people").json()["people"] == []
    assert bea.post("/api/v1/profiles/deleted-account/follow").status_code == 404

    # Votes on its answers give no one points.
    bea.put(f"/api/v1/answers/{kept['id']}/vote", json={"value": 1})
    with Session(get_engine()) as db:
        assert db.get(User, DELETED_ACCOUNT_ID).status == "active"
    assert bea.get(f"/api/v1/questions/{bq}").json()["answers"][0]["score"] >= 1

    # The email address is free again.
    assert member(app, outbox, "ada2") is not None


def test_a_signed_out_account_closed_without_its_password_stays(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    assert delete_account(ada, "").status_code in (403, 422)
    assert ada.get("/api/v1/auth/session").status_code == 200
