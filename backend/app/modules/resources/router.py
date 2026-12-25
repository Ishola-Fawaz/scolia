import hashlib
import tempfile
import uuid
from pathlib import Path
from urllib.parse import unquote

from fastapi import APIRouter, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy import select

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.rate_limit import limit
from app.integrations.storage import disposition
from app.modules.auth.dependencies import Db, Member, OptionalSession, VerifiedUser
from app.modules.files import service as files
from app.modules.profiles.models import Profile
from app.modules.resources import service
from app.modules.resources.schemas import (
    Category,
    ResourceEdit,
    ResourceIn,
    ResourceOut,
    ResourcePage,
    StorageOut,
    UploadOut,
)

router = APIRouter(tags=["resources"])
HOUR = 3600


@router.post("/uploads", status_code=status.HTTP_201_CREATED)
async def upload(request: Request, user: Member, db: Db) -> UploadOut:
    """The file is the request body, and its name is in X-File-Name (URL-encoded). It's
    stored, then waits for POST /resources, which checks it. Unused uploads go after an hour."""
    files.storage()
    name = files.clean_name(unquote(request.headers.get("X-File-Name", "")))
    if not name:
        raise AppError(422, "validation_error", "Say what the file is called.")
    await run_in_threadpool(limit, f"upload:{user.id}", 30, HOUR)
    declared = request.headers.get("Content-Length", "")
    if declared.isdigit():  # refuse early, before the file is sent
        await run_in_threadpool(files.can_upload, db, user, int(declared), name)
    max_bytes = get_settings().upload_max_bytes
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "upload"
        digest, size = hashlib.sha256(), 0
        with path.open("wb") as out:
            async for chunk in request.stream():
                size += len(chunk)
                if size > max_bytes:
                    raise AppError(
                        413,
                        "file_too_big",
                        f"Files can be up to {get_settings().upload_max_mb} MB.",
                    )
                digest.update(chunk)
                out.write(chunk)
        file = await run_in_threadpool(files.store, db, user, path, name, digest.hexdigest())
    return UploadOut(id=file.id, name=file.name, size=file.size)


@router.get("/library/storage")
def storage(db: Db, session: OptionalSession) -> StorageOut:
    return service.storage_out(db, session.user if session else None)


@router.get("/resources")
def list_resources(
    db: Db,
    session: OptionalSession,
    cursor: str | None = None,
    community: str | None = None,
    category: Category | None = None,
    author: str | None = None,
) -> ResourcePage:
    viewer = session.user if session else None
    by = None
    if author:
        profile = db.scalar(select(Profile).where(Profile.username == author.lower()))
        if profile is None:
            return ResourcePage(items=[], next_cursor=None)
        by = profile.user
    return service.library(
        db, viewer, cursor=cursor, community=community, category=category, author=by
    )


@router.post("/resources", status_code=status.HTTP_201_CREATED)
def create_resource(data: ResourceIn, user: Member, db: Db) -> ResourceOut:
    limit(f"resource:{user.id}", 30, HOUR)
    return service.to_out(db, [service.create(db, user, data)], user)[0]


@router.get("/resources/{resource_id}")
def get_resource(resource_id: uuid.UUID, db: Db, session: OptionalSession) -> ResourceOut:
    viewer = session.user if session else None
    return service.to_out(db, [service.get(db, resource_id, viewer)], viewer)[0]


@router.patch("/resources/{resource_id}")
def edit_resource(resource_id: uuid.UUID, data: ResourceEdit, user: Member, db: Db) -> ResourceOut:
    return service.to_out(db, [service.edit(db, resource_id, user, data)], user)[0]


@router.delete("/resources/{resource_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resource(resource_id: uuid.UUID, user: Member, db: Db) -> None:
    service.delete(db, resource_id, user)


def _send(target, file, inline: bool):
    if isinstance(target, str):
        return RedirectResponse(target, status_code=status.HTTP_302_FOUND)
    return FileResponse(
        target,
        media_type=file.content_type,
        headers={
            "Content-Disposition": disposition(file.name, inline),
            "Cache-Control": "private, no-store",
        },
    )


@router.get("/resources/{resource_id}/download")
def download(resource_id: uuid.UUID, user: VerifiedUser, db: Db):
    limit(f"download:{user.id}", 200, HOUR)
    return _send(*service.download(db, resource_id, user), inline=False)


@router.get("/resources/{resource_id}/preview")
def preview(resource_id: uuid.UUID, user: VerifiedUser, db: Db):
    """An image, shown on its page."""
    limit(f"preview:{user.id}", 600, HOUR)
    return _send(*service.download(db, resource_id, user, inline=True), inline=True)
