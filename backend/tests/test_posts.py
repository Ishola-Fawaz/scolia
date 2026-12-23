import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.helpers import member

pytestmark = pytest.mark.usefixtures("db_tables")


@pytest.fixture
def app(database):
    return create_app()


def post(client: TestClient, body: str = "What is entropy, really?") -> dict:
    response = client.post("/api/v1/posts", json={"body": body})
    assert response.status_code == 201, response.text
    return response.json()


def test_post_markdown_is_sanitised(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    body = "**Bold** <script>alert(1)</script> [x](javascript:alert(1)) [ok](https://example.org)"
    created = post(ada, body)
    html = created["body_html"]
    assert "<strong>Bold</strong>" in html and "<script" not in html
    assert 'href="javascript' not in html and 'rel="noopener noreferrer nofollow ugc"' in html
    assert created["author"] == {"username": "ada", "display_name": None, "deleted": False}
    assert created["viewer"]["own"] is True


def test_posting_needs_profile_and_csrf(app, outbox) -> None:
    anon = TestClient(app)
    assert anon.post("/api/v1/posts", json={"body": "hi"}).status_code == 401
    ada = member(app, outbox, "ada")
    del ada.headers["X-CSRF-Token"]
    assert ada.post("/api/v1/posts", json={"body": "hi"}).status_code == 403


@pytest.mark.parametrize("body", ["", "   ", "x" * 2001])
def test_post_length_limits(app, outbox, body: str) -> None:
    ada = member(app, outbox, "ada")
    assert ada.post("/api/v1/posts", json={"body": body}).status_code == 422


def test_only_the_author_can_edit_or_delete(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    created = post(ada)
    url = f"/api/v1/posts/{created['id']}"
    assert bea.patch(url, json={"body": "hacked"}).status_code == 403
    assert bea.delete(url).status_code == 403

    edited = ada.patch(url, json={"body": "Edited *text*"}).json()
    assert edited["edited_at"] and "<em>text</em>" in edited["body_html"]
    assert ada.delete(url).status_code == 204
    assert TestClient(app).get(url).status_code == 404


def test_latest_feed_pages_without_gaps(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    ids = [post(ada, f"Post {i}")["id"] for i in range(25)]
    first = TestClient(app).get("/api/v1/feed?tab=latest").json()
    second = TestClient(app).get(f"/api/v1/feed?tab=latest&cursor={first['next_cursor']}").json()
    seen = [p["id"] for p in first["items"] + second["items"]]
    assert seen == list(reversed(ids)) and second["next_cursor"] is None


def test_following_feed(app, outbox) -> None:
    ada, bea, cal = (member(app, outbox, n) for n in ("ada", "bea", "cal"))
    post(bea, "From bea")
    post(cal, "From cal")
    assert ada.post("/api/v1/profiles/bea/follow").status_code == 204
    bodies = [p["body"] for p in ada.get("/api/v1/feed?tab=following").json()["items"]]
    assert bodies == ["From bea"]
    assert TestClient(app).get("/api/v1/feed?tab=following").json()["items"] == []


def test_for_you_limits_posts_per_author(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    for i in range(6):
        post(ada, f"ada {i}")
    post(bea, "bea 0")
    authors = [p["author"]["username"] for p in TestClient(app).get("/api/v1/feed").json()["items"]]
    assert "bea" in authors[:3]  # bea isn't buried under ada's six posts.


def test_insightful_and_bookmarks(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    pid = post(ada)["id"]
    assert bea.put(f"/api/v1/posts/{pid}/reaction").json() == {
        "insightful": True,
        "insightful_count": 1,
    }
    assert bea.put(f"/api/v1/posts/{pid}/reaction").json()["insightful_count"] == 1  # once only
    assert bea.put(f"/api/v1/posts/{pid}/bookmark").status_code == 204
    seen = bea.get(f"/api/v1/posts/{pid}").json()["viewer"]
    assert seen == {"insightful": True, "bookmarked": True, "own": False, "moderate": False}
    assert [p["id"] for p in bea.get("/api/v1/bookmarks").json()["items"]] == [pid]
    assert ada.get("/api/v1/bookmarks").json()["items"] == []  # Bookmarks are private.

    assert bea.delete(f"/api/v1/posts/{pid}/reaction").json()["insightful_count"] == 0
    assert bea.delete(f"/api/v1/posts/{pid}/reaction").json()["insightful_count"] == 0


def test_threaded_comments(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    pid = post(ada)["id"]
    url = f"/api/v1/posts/{pid}/comments"
    parent = None
    for depth in range(3):
        reply = bea.post(url, json={"body": f"level {depth}", "parent_id": parent})
        assert reply.status_code == 201 and reply.json()["depth"] == depth
        parent = reply.json()["id"]
    too_deep = ada.post(url, json={"body": "level 3", "parent_id": parent})
    assert too_deep.status_code == 422 and too_deep.json()["error"]["code"] == "too_deep"
    assert ada.get(f"/api/v1/posts/{pid}").json()["comment_count"] == 3


def test_deleted_comment_keeps_its_place(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    pid = post(ada)["id"]
    first = bea.post(f"/api/v1/posts/{pid}/comments", json={"body": "first"}).json()
    ada.post(f"/api/v1/posts/{pid}/comments", json={"body": "answer", "parent_id": first["id"]})
    assert ada.delete(f"/api/v1/comments/{first['id']}").status_code == 403
    assert bea.delete(f"/api/v1/comments/{first['id']}").status_code == 204

    comments = TestClient(app).get(f"/api/v1/posts/{pid}/comments").json()
    assert [c["status"] for c in comments] == ["deleted", "published"]
    assert comments[0]["body"] == "" and comments[0]["author"] is None
    assert ada.get(f"/api/v1/posts/{pid}").json()["comment_count"] == 1


def test_reply_must_belong_to_the_same_post(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    one, two = post(ada, "one")["id"], post(ada, "two")["id"]
    c = ada.post(f"/api/v1/posts/{one}/comments", json={"body": "on one"}).json()
    wrong = ada.post(f"/api/v1/posts/{two}/comments", json={"body": "x", "parent_id": c["id"]})
    assert wrong.status_code == 404


def test_bad_cursor_is_a_clear_error(app) -> None:
    response = TestClient(app).get("/api/v1/feed?tab=latest&cursor=nonsense")
    assert response.status_code == 400 and response.json()["error"]["code"] == "bad_cursor"
