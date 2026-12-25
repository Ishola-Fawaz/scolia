import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.modules.search.service import prefix_query
from tests.helpers import make_moderator, member

pytestmark = pytest.mark.usefixtures("db_tables")


@pytest.fixture
def app(database):
    return create_app()


def find(client: TestClient, q: str, **params) -> dict:
    response = client.get("/api/v1/search", params={"q": q, **params})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("entro", "entro:*"),
        ("Entropy LAW", "entropy:* & law:*"),
        ("a&b | !c:* 'x'", "a:* & b:* & c:* & x:*"),
        ("!!! &&", None),
    ],
)
def test_prefix_query_is_always_safe(raw: str, expected: str | None) -> None:
    assert prefix_query(raw) == expected


def test_finds_posts_and_questions_by_word_prefix(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    ada.post("/api/v1/posts", json={"body": "Notes on thermodynamics and entropy"})
    ada.post("/api/v1/posts", json={"body": "Nothing to see here"})
    ada.post(
        "/api/v1/questions",
        json={"title": "Why does entropy always increase?", "body": "Closed systems."},
    )
    ada.post(
        "/api/v1/questions",
        json={"title": "A question about cell biology", "body": "Mentions entropy once."},
    )
    found = find(TestClient(app), "entro")
    assert [p["body"] for p in found["posts"]] == ["Notes on thermodynamics and entropy"]
    # The title match ranks above the body-only match.
    assert [q["title"] for q in found["questions"]] == [
        "Why does entropy always increase?",
        "A question about cell biology",
    ]
    assert find(TestClient(app), "entropy closed")["questions"][0]["title"].startswith("Why")
    # Stemming: "increasing" finds "increase".
    assert len(find(TestClient(app), "increasing")["questions"]) == 1


def test_finds_people_and_communities(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    ada.put(
        "/api/v1/profiles/me",
        json={"username": "ada", "display_name": "Ada Obi", "institution": "University of Lagos"},
    )
    member(app, outbox, "adebayo")
    mod = member(app, outbox, "mod")
    make_moderator("mod")
    mod.post("/api/v1/communities", json={"slug": "physics", "name": "Physics"})

    people = find(TestClient(app), "ad", type="people")["people"]
    assert [p["username"] for p in people] == ["ada", "adebayo"]
    lagos = find(TestClient(app), "lagos")["people"]
    assert lagos == [
        {
            "username": "ada",
            "display_name": "Ada Obi",
            "institution": "University of Lagos",
            "bio": None,
        }
    ]
    assert [c["slug"] for c in find(TestClient(app), "phys")["communities"]] == ["physics"]
    # Wildcards are literal text, not patterns.
    assert find(TestClient(app), "%")["people"] == []


def test_search_respects_blocks_removals_and_deletions(app, outbox) -> None:
    ada, bea, mod = (member(app, outbox, n) for n in ("ada", "bea", "mod"))
    make_moderator("mod")
    bea.post("/api/v1/posts", json={"body": "Quantum tunnelling explained"})
    gone = bea.post("/api/v1/posts", json={"body": "Quantum spam"}).json()
    deleted = bea.post("/api/v1/posts", json={"body": "Quantum draft"}).json()
    bea.delete(f"/api/v1/posts/{deleted['id']}")
    ada.post(
        "/api/v1/reports", json={"reason": "spam", "target_type": "post", "target_id": gone["id"]}
    )
    report = mod.get("/api/v1/moderation/reports").json()[0]
    mod.post(f"/api/v1/moderation/reports/{report['id']}/resolve", json={"action": "remove"})

    assert [p["body"] for p in find(ada, "quantum")["posts"]] == ["Quantum tunnelling explained"]
    ada.post("/api/v1/profiles/bea/block")
    found = find(ada, "quantum")
    assert found["posts"] == []
    assert find(ada, "bea", type="people")["people"] == []
    assert find(bea, "ada", type="people")["people"] == []  # blocked either way


def test_one_type_pages_and_validates(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    for i in range(23):
        ada.post("/api/v1/posts", json={"body": f"Lecture {i} on optics"})
    anon = TestClient(app)
    preview = find(anon, "optics")
    assert len(preview["posts"]) == 5 and preview["next_cursor"] is None
    first = find(anon, "optics", type="posts")
    second = find(anon, "optics", type="posts", cursor=first["next_cursor"])
    bodies = [p["body"] for p in first["posts"] + second["posts"]]
    assert len(bodies) == 23 == len(set(bodies)) and second["next_cursor"] is None

    assert anon.get("/api/v1/search", params={"q": ""}).status_code == 422
    assert anon.get("/api/v1/search", params={"q": "x" * 101}).status_code == 422
    assert anon.get("/api/v1/search", params={"q": "x", "type": "files"}).status_code == 422
    assert find(anon, "&&&") == {
        "posts": [],
        "questions": [],
        "people": [],
        "communities": [],
        "resources": [],
        "next_cursor": None,
    }
