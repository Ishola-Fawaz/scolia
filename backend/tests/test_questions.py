import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.helpers import give_reputation, make_moderator, member, reputation_of

pytestmark = pytest.mark.usefixtures("db_tables")


@pytest.fixture
def app(database):
    return create_app()


def ask(client: TestClient, title: str = "Why does entropy always increase?", **extra) -> dict:
    response = client.post(
        "/api/v1/questions", json={"title": title, "body": "In *closed* systems.", **extra}
    )
    assert response.status_code == 201, response.text
    return response.json()


def answer(client: TestClient, qid: str, body: str = "Because of statistics.") -> dict:
    response = client.post(f"/api/v1/questions/{qid}/answers", json={"body": body})
    assert response.status_code == 201, response.text
    return response.json()


def rep(username: str) -> int:
    stored, summed = reputation_of(username)
    assert stored == summed, "the total must equal the sum of events"
    return stored


def test_ask_validates_and_renders(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    assert TestClient(app).post("/api/v1/questions", json={}).status_code in (401, 403)
    short = {"title": "Why?", "body": "x"}
    assert ada.post("/api/v1/questions", json=short).status_code == 422
    q = ask(ada)
    assert "<em>closed</em>" in q["body_html"] and q["answers"] == []
    assert q["viewer"] == {"vote": 0, "own": True, "moderate": False}
    assert q["community"] is None


def test_answer_vote_accept_and_reputation(app, outbox) -> None:
    ada, bea, cyd = (member(app, outbox, n) for n in ("ada", "bea", "cyd"))
    q = ask(ada)
    qid = q["id"]
    a = answer(bea, qid)

    # Question upvote: +2 to the asker. Changing your mind replaces the old vote.
    assert bea.put(f"/api/v1/questions/{qid}/vote", json={"value": 1}).json() == {
        "score": 1,
        "vote": 1,
    }
    assert rep("ada") == 2
    assert ada.put(f"/api/v1/questions/{qid}/vote", json={"value": 1}).status_code == 403

    # Answer upvote: +5. Withdrawing it takes the points back.
    url = f"/api/v1/answers/{a['id']}/vote"
    assert cyd.put(url, json={"value": 1}).json()["score"] == 1
    assert cyd.put(url, json={"value": 1}).json()["score"] == 1  # idempotent
    assert rep("bea") == 5
    assert cyd.delete(url).json() == {"score": 0, "vote": 0}
    assert rep("bea") == 0
    cyd.put(url, json={"value": 1})

    # Only the asker accepts: +15 to the answerer.
    accept = f"/api/v1/questions/{qid}/accepted"
    assert bea.put(accept, json={"answer_id": a["id"]}).status_code == 403
    detail = ada.put(accept, json={"answer_id": a["id"]}).json()
    assert detail["accepted_answer_id"] == a["id"] and detail["answers"][0]["accepted"]
    assert rep("bea") == 20

    # Switching the accepted answer moves the bonus.
    other = answer(cyd, qid, "A different view.")
    ada.put(accept, json={"answer_id": other["id"]})
    assert rep("bea") == 5 and rep("cyd") == 15
    shown = TestClient(app).get(f"/api/v1/questions/{qid}").json()
    assert [x["id"] for x in shown["answers"]] == [other["id"], a["id"]]
    ada.delete(accept)
    assert rep("cyd") == 0


def test_self_accept_earns_nothing(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    q = ask(ada)
    own = answer(ada, q["id"])
    assert ada.put(
        f"/api/v1/questions/{q['id']}/accepted", json={"answer_id": own["id"]}
    ).is_success
    assert rep("ada") == 0


def test_downvotes_need_reputation(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    q = ask(ada)
    url = f"/api/v1/questions/{q['id']}/vote"
    denied = bea.put(url, json={"value": -1})
    assert denied.status_code == 403 and denied.json()["error"]["code"] == "not_enough_reputation"
    give_reputation("bea", 15)
    assert bea.put(url, json={"value": -1}).json() == {"score": -1, "vote": -1}
    assert rep("ada") == -1
    assert bea.put(url, json={"value": 1}).json()["score"] == 1  # flip
    assert rep("ada") == 2
    assert bea.put(url, json={"value": 0}).status_code == 422


def test_ownership_and_deletion_rules(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    q = ask(ada)
    qurl = f"/api/v1/questions/{q['id']}"
    edit = {"title": "Why does entropy increase over time?", "body": "Edited"}
    assert bea.patch(qurl, json=edit).status_code == 403
    assert ada.patch(qurl, json=edit).json()["edited_at"]

    a = answer(bea, q["id"])
    assert ada.patch(f"/api/v1/answers/{a['id']}", json={"body": "x"}).status_code == 403
    assert ada.delete(qurl).json()["error"]["code"] == "has_answers"

    # Deleting an accepted, upvoted answer reverses everything it earned.
    ada.put(f"/api/v1/answers/{a['id']}/vote", json={"value": 1})
    ada.put(f"{qurl}/accepted", json={"answer_id": a["id"]})
    assert rep("bea") == 20
    assert bea.delete(f"/api/v1/answers/{a['id']}").status_code == 204
    assert rep("bea") == 0
    after = ada.get(qurl).json()
    assert after["answer_count"] == 0 and after["accepted_answer_id"] is None
    assert after["answers"] == []

    assert ada.delete(qurl).status_code == 204
    assert TestClient(app).get(qurl).status_code == 404


def test_lists_tabs_and_paging(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    ids = [ask(ada, f"Question number {i:02d} about physics")["id"] for i in range(23)]
    answer(bea, ids[0])
    bea.put(f"/api/v1/questions/{ids[5]}/vote", json={"value": 1})

    anon = TestClient(app)
    first = anon.get("/api/v1/questions").json()
    second = anon.get("/api/v1/questions", params={"cursor": first["next_cursor"]}).json()
    seen = [q["id"] for q in first["items"] + second["items"]]
    assert seen == list(reversed(ids)) and second["next_cursor"] is None

    unanswered = anon.get("/api/v1/questions", params={"tab": "unanswered"}).json()
    assert ids[0] not in [q["id"] for q in unanswered["items"]]
    top = anon.get("/api/v1/questions", params={"tab": "top"}).json()
    assert top["items"][0]["id"] == ids[5] and top["next_cursor"]
    assert anon.get("/api/v1/questions", params={"cursor": "junk"}).status_code == 400


def test_community_questions(app, outbox) -> None:
    mod, bea = member(app, outbox, "mod"), member(app, outbox, "bea")
    make_moderator("mod")
    mod.post("/api/v1/communities", json={"slug": "physics", "name": "Physics"})
    body = {"title": "What is a phonon, intuitively?", "body": "x", "community": "physics"}
    assert bea.post("/api/v1/questions", json=body).status_code == 403
    bea.put("/api/v1/communities/physics/membership")
    q = ask(bea, **{k: v for k, v in body.items() if k != "body"})
    ask(bea, "A question outside any community")
    listed = TestClient(app).get("/api/v1/questions", params={"community": "physics"}).json()
    assert [x["id"] for x in listed["items"]] == [q["id"]]


def test_blocks_hide_questions_and_answers(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    q = ask(ada)
    a = answer(bea, q["id"])
    ada.post("/api/v1/profiles/bea/block")
    assert bea.get(f"/api/v1/questions/{q['id']}").status_code == 404
    assert bea.get("/api/v1/questions").json()["items"] == []
    shown = ada.get(f"/api/v1/questions/{q['id']}").json()["answers"][0]
    assert shown["status"] == "hidden" and shown["author"] is None and shown["body"] == ""
    assert ada.put(f"/api/v1/answers/{a['id']}/vote", json={"value": 1}).status_code == 404


def test_moderator_removal_reverses_reputation(app, outbox) -> None:
    ada, bea, mod = (member(app, outbox, n) for n in ("ada", "bea", "mod"))
    make_moderator("mod")
    q = ask(ada)
    a = answer(bea, q["id"])
    mod.put(f"/api/v1/questions/{q['id']}/vote", json={"value": 1})
    mod.put(f"/api/v1/answers/{a['id']}/vote", json={"value": 1})
    ada.put(f"/api/v1/questions/{q['id']}/accepted", json={"answer_id": a["id"]})
    assert rep("ada") == 2 and rep("bea") == 20

    report = {"reason": "spam", "target_type": "answer", "target_id": a["id"]}
    assert ada.post("/api/v1/reports", json=report).status_code == 202
    queued = mod.get("/api/v1/moderation/reports").json()[0]
    assert queued["question_id"] == q["id"] and queued["post_id"] is None
    resolve = f"/api/v1/moderation/reports/{queued['id']}/resolve"
    assert mod.post(resolve, json={"action": "remove"}).status_code == 204
    assert rep("bea") == 0
    after = ada.get(f"/api/v1/questions/{q['id']}").json()
    assert after["accepted_answer_id"] is None and after["answers"][0]["status"] == "removed"

    report = {"reason": "spam", "target_type": "question", "target_id": q["id"]}
    bea.post("/api/v1/reports", json=report)
    queued = mod.get("/api/v1/moderation/reports").json()[0]
    assert queued["target_excerpt"].startswith("Why does entropy")
    mod.post(f"/api/v1/moderation/reports/{queued['id']}/resolve", json={"action": "remove"})
    assert rep("ada") == 0
    removed = TestClient(app).get(f"/api/v1/questions/{q['id']}").json()
    assert removed["status"] == "removed" and removed["title"] == "" and removed["answers"] == []


def test_profile_shows_reputation(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    q = ask(ada)
    bea.put(f"/api/v1/questions/{q['id']}/vote", json={"value": 1})
    assert TestClient(app).get("/api/v1/profiles/ada").json()["reputation"] == 2
