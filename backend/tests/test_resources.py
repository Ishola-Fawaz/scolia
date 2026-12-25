"""The resource library: uploading, checks, browsing, downloading and moderation."""

from datetime import timedelta
from pathlib import Path
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_engine
from app.integrations.storage import get_storage
from app.main import create_app
from app.modules.files.models import File
from tests import samples
from tests.helpers import give_reputation, make_moderator, member

pytestmark = pytest.mark.usefixtures("db_tables")


@pytest.fixture
def app(database):
    return create_app()


def upload(client: TestClient, data: bytes, name: str = "notes.pdf"):
    return client.post("/api/v1/uploads", content=data, headers={"X-File-Name": quote(name)})


def share(client: TestClient, data: bytes | None = None, name: str = "notes.pdf", **fields):
    uploaded = upload(client, samples.pdf() if data is None else data, name)
    assert uploaded.status_code == 201, uploaded.text
    body = {
        "file_id": uploaded.json()["id"],
        "title": "Thermodynamics, week 6",
        "body": "Lecture notes on **entropy**.",
        "category": "notes",
        "rights_confirmed": True,
        **fields,
    }
    return client.post("/api/v1/resources", json=body)


def stored(key: str) -> Path:
    return get_storage().path(key)


def file_row(resource_id: str) -> File:
    with Session(get_engine()) as db:
        from app.modules.resources.models import Resource

        return db.get(Resource, resource_id).file


def test_a_shared_pdf_is_checked_then_listed_and_downloaded(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    created = share(ada)
    assert created.status_code == 201, created.text
    resource = created.json()
    assert resource["file"] | {"excerpt": None} == {
        "name": "notes.pdf",
        "kind": "pdf",
        "size": len(samples.pdf()),
        "pages": 1,
        "width": None,
        "height": None,
        "status": "available",  # checked straight away in tests
        "virus_scanned": False,  # no ClamAV here: Scolia's own checks only
        "excerpt": None,
        "problem": None,
    }
    assert resource["body_html"] == "<p>Lecture notes on <strong>entropy</strong>.</p>\n"
    assert resource["viewer"] == {"own": True, "moderate": False, "can_download": True}

    anyone = TestClient(app)
    listed = anyone.get("/api/v1/resources").json()["items"]
    assert [r["id"] for r in listed] == [resource["id"]]
    assert listed[0]["file"]["excerpt"] == "Entropy always increases"
    assert listed[0]["viewer"]["can_download"] is False  # visitors browse, members download
    assert anyone.get(f"/api/v1/resources/{resource['id']}/download").status_code == 401

    got = bea.get(f"/api/v1/resources/{resource['id']}/download")
    assert got.status_code == 200 and got.content == samples.pdf()
    assert got.headers["content-type"] == "application/pdf"
    assert got.headers["content-disposition"].startswith('attachment; filename="notes.pdf"')
    assert bea.get(f"/api/v1/resources/{resource['id']}").json()["download_count"] == 1
    assert bea.get(f"/api/v1/resources/{resource['id']}/preview").status_code == 404  # not an image

    found = anyone.get("/api/v1/search", params={"q": "thermo", "type": "resources"}).json()
    assert [r["id"] for r in found["resources"]] == [resource["id"]]
    assert anyone.get("/api/v1/resources", params={"category": "slides"}).json()["items"] == []
    by_ada = anyone.get("/api/v1/resources", params={"author": "ada"}).json()["items"]
    assert len(by_ada) == 1


def test_a_refused_file_is_shown_only_to_its_uploader(app, outbox) -> None:
    ada, bea = member(app, outbox, "ada"), member(app, outbox, "bea")
    macros = samples.docx(extra={"word/vbaProject.bin": b"x"})
    resource = share(ada, macros, "plan.docx").json()
    assert resource["file"]["status"] == "rejected"
    assert "macros" in resource["file"]["problem"]
    assert resource["viewer"]["can_download"] is False
    assert not stored(file_row(resource["id"]).storage_key).exists()  # its bytes are gone

    assert bea.get(f"/api/v1/resources/{resource['id']}").status_code == 404
    assert bea.get("/api/v1/resources").json()["items"] == []
    mine = ada.get("/api/v1/resources", params={"author": "ada"}).json()["items"]
    assert [r["file"]["status"] for r in mine] == ["rejected"]
    assert ada.delete(f"/api/v1/resources/{resource['id']}").status_code == 204
    assert ada.get("/api/v1/resources", params={"author": "ada"}).json()["items"] == []


def test_photos_are_stored_without_their_metadata(app, outbox) -> None:
    ada = member(app, outbox, "ada")
    resource = share(ada, samples.jpeg(), "board.jpg", category="other").json()
    assert resource["file"]["status"] == "available"
    assert (resource["file"]["width"], resource["file"]["height"]) == (4, 3)
    shown = ada.get(f"/api/v1/resources/{resource['id']}/preview")
    assert shown.status_code == 200 and shown.headers["content-type"] == "image/jpeg"
    assert shown.headers["content-disposition"].startswith("inline")
    assert b"GPS" not in shown.content and b"motion photo" not in shown.content
    assert resource["file"]["size"] == len(shown.content) < len(samples.jpeg())


def test_upload_limits(app, outbox, monkeypatch) -> None:
    ada = member(app, outbox, "ada")
    refused = upload(ada, b"MZ", "setup.exe")
    assert refused.status_code == 422 and refused.json()["error"]["code"] == "unsupported_type"
    assert upload(ada, b"", "empty.txt").json()["error"]["code"] == "empty_file"
    settings = get_settings()
    monkeypatch.setattr(settings, "upload_max_mb", 0)
    assert upload(ada, b"hello", "a.txt").json()["error"]["code"] == "file_too_big"
    monkeypatch.setattr(settings, "upload_max_mb", 25)
    monkeypatch.setattr(settings, "upload_quota_mb", 1)
    assert upload(ada, b"x" * 700_000, "big.txt").status_code == 201
    full = upload(ada, b"x" * 400_000, "more.txt")
    assert full.status_code == 413 and full.json()["error"]["code"] == "quota_full"
    assert ada.get("/api/v1/library/storage").json()["used"] == 700_000

    unconfirmed = share(ada, b"text", "a.txt", rights_confirmed=False)
    assert unconfirmed.status_code == 422
    assert "rights_confirmed" in unconfirmed.json()["error"]["fields"]
    someone_elses = member(app, outbox, "bea").post(
        "/api/v1/resources",
        json={
            "file_id": upload(ada, b"mine", "m.txt").json()["id"],
            "title": "Not yours",
            "category": "notes",
            "rights_confirmed": True,
        },
    )
    assert someone_elses.status_code == 422
    visitor = TestClient(app)
    assert upload(visitor, b"x", "a.txt").status_code == 401


def test_uploads_can_be_switched_off(app, outbox, monkeypatch) -> None:
    ada = member(app, outbox, "ada")
    monkeypatch.setattr(get_settings(), "storage_backend", "none")
    get_storage.cache_clear()
    try:
        off = upload(ada, b"hello", "a.txt")
        assert off.status_code == 503 and off.json()["error"]["code"] == "uploads_off"
        assert ada.get("/api/v1/library/storage").json()["enabled"] is False
    finally:
        monkeypatch.undo()
        get_storage.cache_clear()


def test_unused_uploads_are_cleaned_up(app, outbox) -> None:
    from app.modules.files.service import clean_up

    ada = member(app, outbox, "ada")
    file_id = upload(ada, b"draft", "draft.txt").json()["id"]
    with Session(get_engine()) as db:
        key = db.get(File, file_id).storage_key
        assert clean_up(db) == 0  # less than an hour old
        two_hours_ago = File.created_at - timedelta(hours=2)
        db.execute(update(File).where(File.id == file_id).values(created_at=two_hours_ago))
        db.commit()
        assert stored(key).exists()
        assert clean_up(db) == 1
        assert db.get(File, file_id) is None
    assert not stored(key).exists()


def test_communities_blocks_and_moderators(app, outbox) -> None:
    ada, bea, mod = (member(app, outbox, n) for n in ("ada", "bea", "mod"))
    make_moderator("mod")
    give_reputation("ada", 50)
    ada.post("/api/v1/communities", json={"slug": "physics", "name": "Physics"})
    outsider = share(bea, community="physics")
    assert outsider.status_code == 403
    bea.put("/api/v1/communities/physics/membership")
    resource = share(bea, community="physics").json()
    assert ada.get(f"/api/v1/resources/{resource['id']}").json()["viewer"]["moderate"] is True
    in_physics = TestClient(app).get("/api/v1/resources", params={"community": "physics"})
    assert len(in_physics.json()["items"]) == 1

    ada.post("/api/v1/profiles/bea/block")
    assert ada.get(f"/api/v1/resources/{resource['id']}").status_code == 404
    ada.delete("/api/v1/profiles/bea/block")

    # A report, then a community moderator's removal, which its uploader can appeal.
    assert (
        mod.post(
            "/api/v1/reports",
            json={"target_type": "resource", "target_id": resource["id"], "reason": "spam"},
        ).status_code
        == 202
    )
    queue = mod.get("/api/v1/moderation/reports").json()
    assert queue[0]["resource_id"] == resource["id"]
    assert queue[0]["target_excerpt"].startswith("Thermodynamics, week 6")
    removed = ada.post(
        "/api/v1/communities/physics/removals",
        json={"target_type": "resource", "target_id": resource["id"], "note": "Rule 2"},
    )
    assert removed.status_code == 204
    assert ada.get(f"/api/v1/resources/{resource['id']}").status_code == 404
    notice = bea.get("/api/v1/notifications").json()["items"][0]
    assert notice["kind"] == "content_removed" and notice["target_type"] == "resource"
    decision = bea.get(f"/api/v1/decisions/{notice['action_id']}").json()
    assert decision["can_appeal"] is True and decision["copyright"] is None
    kept = bea.delete(f"/api/v1/resources/{resource['id']}")
    assert kept.status_code == 409  # kept while it can be appealed


def test_export_and_erasure_include_uploads(app, outbox) -> None:
    from app.modules.accounts.service import erase
    from app.modules.users.models import User

    ada = member(app, outbox, "ada")
    resource = share(ada).json()
    exported = ada.get("/api/v1/account/export").json()
    assert [r["title"] for r in exported["resources"]] == ["Thermodynamics, week 6"]
    assert exported["resources"][0]["file"]["sha256"]
    key = file_row(resource["id"]).storage_key
    with Session(get_engine()) as db:
        user = db.scalar(select(User).where(User.email == "ada@example.com"))
        erase(db, user)
        db.commit()
    assert not stored(key).exists()
    assert TestClient(app).get("/api/v1/resources").json()["items"] == []
