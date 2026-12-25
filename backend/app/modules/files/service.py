"""Uploads: storing them, checking them, and deleting them (ARCHITECTURE.md 8.3).

An upload is written to private storage under a random key, then a job on its own queue
fetches it back and checks it: its real type, macros, scripts and other active content,
files removed for copyright and, when ClamAV is set up, viruses. The type checks run in a
separate, limited process (app/sandbox). Only then can anyone else download it.
"""

import hashlib
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.integrations import clamav
from app.integrations.storage import Storage, StorageError, get_storage
from app.jobs.queue import Retry, enqueue, task
from app.modules.copyright.models import CopyrightStrike
from app.modules.files.models import BlockedFile, File
from app.modules.users.models import User
from app.sandbox.inspect import EXTENSIONS, KINDS, Inspection, extension, inspect

logger = logging.getLogger("scolia.files")

SANDBOX_SECONDS = 60
UNATTACHED_HOURS = 1
COUNTED = ("uploading", "uploaded", "checking", "available", "quarantined")

# What the uploader is told when a file fails a check.
PROBLEMS = {
    "unsupported_type": "Scolia accepts PDF, Word, PowerPoint, Excel, PNG, JPEG, plain "
    "text, Markdown and CSV files.",
    "name_mismatch": "This file's contents don't match its name. Check it's the file you meant.",
    "encrypted": "This file is password-protected or encrypted. Upload an unprotected copy.",
    "active_content": "This file contains scripts or other files, which Scolia doesn't "
    "accept. Save it again as a plain PDF or document.",
    "macros": "This file contains macros, which Scolia doesn't accept. Save it without macros "
    "(.docx, .pptx or .xlsx).",
    "embedded_objects": "This document contains embedded objects, such as old-style "
    "equations. Save it as a PDF and upload that.",
    "external_links": "This document loads content from the internet when it opens. Save it "
    "as a PDF and upload that.",
    "too_complex": "This file is too large or complex to check.",
    "damaged": "This file seems to be damaged, so Scolia couldn't check it.",
    "copyright_blocked": "This file was removed after a copyright notice, so it can't be "
    "shared again.",
    "unreadable": "Scolia couldn't finish checking this file, so it isn't available.",
    "malware": "The virus scan found something harmful in this file, so it isn't available.",
}


def _now() -> datetime:
    return datetime.now(UTC)


def storage() -> Storage:
    found = get_storage()
    if found is None:
        raise AppError(503, "uploads_off", "The library isn't set up on this server yet.")
    return found


def clean_name(name: str) -> str:
    """The file's own name without folders or control characters, at most 200 characters."""
    name = name.replace("\\", "/").rsplit("/", 1)[-1]
    name = re.sub(r"[\x00-\x1f\x7f\"<>|*?:]+", "", name).strip(" .")
    if len(name) > 200:
        ext = extension(name)
        name = name[: 200 - len(ext)] + ext
    return name


def used_bytes(db: Session, user: User) -> int:
    return db.scalar(
        select(func.coalesce(func.sum(File.size), 0)).where(
            File.owner_id == user.id, File.status.in_(COUNTED)
        )
    )


def active_strikes(db: Session, user_id: uuid.UUID) -> int:
    return db.scalar(
        select(func.count())
        .select_from(CopyrightStrike)
        .where(CopyrightStrike.user_id == user_id, CopyrightStrike.withdrawn_at.is_(None))
    )


def can_upload(db: Session, user: User, size: int, name: str) -> None:
    """Everything that can be refused before a byte is stored."""
    settings = get_settings()
    if active_strikes(db, user.id) >= settings.copyright_strikes_no_uploads:
        raise AppError(
            403,
            "uploads_restricted",
            "You can't upload files any more, because of repeated copyright notices.",
        )
    if extension(name) not in EXTENSIONS:
        raise AppError(422, "unsupported_type", PROBLEMS["unsupported_type"])
    if size <= 0:
        raise AppError(422, "empty_file", "This file is empty.")
    if size > settings.upload_max_bytes:
        raise AppError(413, "file_too_big", f"Files can be up to {settings.upload_max_mb} MB.")
    if used_bytes(db, user) + size > settings.upload_quota_bytes:
        raise AppError(
            413,
            "quota_full",
            f"This would take you past your {settings.upload_quota_mb} MB of storage. Delete "
            "some of your files first.",
        )


def store(db: Session, user: User, source: Path, name: str, sha256: str) -> File:
    """Write an upload to storage. It waits there, unattached, until a resource uses it."""
    size = source.stat().st_size
    can_upload(db, user, size, name)
    if db.get(BlockedFile, sha256) is not None:
        raise AppError(422, "copyright_blocked", PROBLEMS["copyright_blocked"])
    kind = EXTENSIONS[extension(name)]
    file = File(
        owner_id=user.id,
        storage_key=f"files/{uuid.uuid4().hex}",
        name=name,
        content_type=KINDS[kind][0],
        size=size,
        sha256=sha256,
        status="uploading",
    )
    db.add(file)
    db.commit()  # first, so maintenance can find it if the process stops part-way
    try:
        storage().put(file.storage_key, source, file.content_type)
    except StorageError as exc:
        db.delete(file)
        db.commit()
        logger.warning("upload failed", extra={"context": {"error": str(exc)}})
        raise AppError(
            503, "storage_unavailable", "Scolia couldn't store your file. Try again in a minute."
        ) from exc
    file.status = "uploaded"
    db.commit()
    return file


def attach(db: Session, user: User, file_id: uuid.UUID) -> File:
    """Claim an upload for a resource and queue its checks. The caller commits."""
    file = db.get(File, file_id)
    if file is None or file.owner_id != user.id or file.status != "uploaded":
        raise AppError(
            422, "validation_error", "Upload the file again.", {"file_id": "Upload the file again."}
        )
    file.status = "checking"
    enqueue(db, "files.check", file_id=str(file.id))
    return file


def discard(db: Session, file: File) -> None:
    """Delete a file's row now and its bytes in the background. The caller commits."""
    enqueue(db, "files.delete", key=file.storage_key)
    db.delete(file)


def run_inspector(data: bytes, name: str) -> tuple[Inspection, bytes | None]:
    """Inspect a file in a separate process with no secrets and, on Linux, hard limits."""
    if get_settings().file_checks == "inline":
        return inspect(data, name)
    env = {"PATH": os.environ.get("PATH", "")}
    if os.name == "nt":  # Python can't start on Windows without it
        env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", "")
    try:
        with tempfile.TemporaryDirectory() as cwd:
            done = subprocess.run(  # noqa: S603  (fixed command; the file goes to stdin)
                [sys.executable, "-I", "-B", "-m", "app.sandbox", name],
                input=data,
                capture_output=True,
                timeout=SANDBOX_SECONDS,
                env=env,
                cwd=cwd,
                check=False,
            )
    except subprocess.TimeoutExpired:
        return Inspection(problem="unreadable"), None
    header, _, rest = done.stdout.partition(b"\n")
    try:
        found = json.loads(header) if done.returncode == 0 else None
    except ValueError:
        found = None
    if not isinstance(found, dict):
        logger.warning(
            "file inspector failed",
            extra={"context": {"code": done.returncode, "error": done.stderr[-300:].decode()}},
        )
        return Inspection(problem="unreadable"), None
    changed_size = found.pop("changed", None)
    fields = {k: found.get(k) for k in Inspection.__dataclass_fields__}
    changed = rest if changed_size is not None and len(rest) == changed_size else None
    if changed_size is not None and changed is None:
        return Inspection(problem="unreadable"), None
    return Inspection(**fields), changed


def _finish(db: Session, file: File, status: str, problem: str | None = None) -> None:
    file.status, file.problem, file.checked_at = status, problem, _now()
    if status == "rejected":  # nothing to keep: its bytes go
        enqueue(db, "files.delete", key=file.storage_key)
    db.commit()


@task("files.check", queue="files")
def check(db: Session, file_id: str) -> None:
    file = db.get(File, uuid.UUID(file_id))
    if file is None or file.status != "checking":
        return  # deleted meanwhile, or checked already
    settings = get_settings()
    store_ = storage()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "file"
        try:
            store_.fetch(file.storage_key, path, file.size)
        except StorageError as exc:
            raise Retry("storage unavailable") from exc
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != file.sha256:
            _finish(db, file, "quarantined", "unreadable")
            return
        result, changed = run_inspector(data, file.name)
        if result.problem:
            _finish(
                db,
                file,
                "quarantined" if result.problem == "unreadable" else "rejected",
                result.problem,
            )
            return
        if changed is not None:  # an image without its metadata replaces the original
            path.write_bytes(changed)
            try:
                store_.put(file.storage_key, path, KINDS[result.kind][0])
            except StorageError as exc:
                raise Retry("storage unavailable") from exc
            file.size, file.sha256 = len(changed), hashlib.sha256(changed).hexdigest()
        if db.get(BlockedFile, file.sha256) is not None:
            _finish(db, file, "rejected", "copyright_blocked")
            return
        if settings.clamav_address:
            try:
                found = clamav.scan(path, settings.clamav_address)
            except clamav.ScannerUnavailable as exc:
                raise Retry("scanner unavailable") from exc
            file.virus_scanned = True
            if found:
                logger.warning("malware found", extra={"context": {"file": str(file.id)}})
                _finish(db, file, "quarantined", "malware")
                return
    file.kind = result.kind
    file.content_type = KINDS[result.kind][0]
    ext = KINDS[result.kind][1]
    if not file.name.lower().endswith((ext, ".jpeg") if result.kind == "jpeg" else ext):
        file.name = clean_name(file.name.rsplit(".", 1)[0] + ext)
    file.pages, file.width, file.height = result.pages, result.width, result.height
    file.excerpt = result.excerpt
    _finish(db, file, "available")


@task("files.delete", queue="files")
def delete_bytes(db: Session, key: str) -> None:
    in_use = select(File.id).where(File.storage_key == key, File.status != "rejected")
    if db.scalar(in_use) is not None:
        return  # still in use (a rejected file keeps its row, but not its bytes)
    try:
        storage().delete(key)
    except StorageError as exc:
        raise Retry("storage unavailable") from exc


def clean_up(db: Session) -> int:
    """Delete uploads that never became part of a resource. Runs hourly."""
    stale = list(
        db.scalars(
            select(File).where(
                File.status.in_(("uploading", "uploaded")),
                File.created_at < func.now() - timedelta(hours=UNATTACHED_HOURS),
            )
        )
    )
    for file in stale:
        enqueue(db, "files.delete", key=file.storage_key)
    if stale:
        db.execute(delete(File).where(File.id.in_([f.id for f in stale])))
    db.commit()
    return len(stale)
