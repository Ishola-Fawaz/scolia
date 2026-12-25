"""The resource library: files people share, with a title and a description.

A resource shows in the library once its file has passed its checks. Until then, and when
a file is refused, only its uploader sees it. Anyone can browse; downloading needs an
account, and goes through a link that expires after five minutes.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import Select, and_, or_, select, update
from sqlalchemy.orm import Session

from app.core import pagination
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.markdown import render
from app.modules.communities.service import for_posting, moderated_by
from app.modules.communities.service import get as get_community
from app.modules.communities.service import ref as community_ref
from app.modules.files import service as files
from app.modules.files.models import File
from app.modules.follows.service import blocked_either_way, hidden_ids
from app.modules.posts.service import author_out
from app.modules.resources.models import Resource
from app.modules.resources.schemas import (
    FileOut,
    ResourceEdit,
    ResourceIn,
    ResourceOut,
    ResourcePage,
    ResourceViewer,
    StorageOut,
)
from app.modules.users.models import User

PAGE_SIZE = 20
NOT_FOUND = AppError(404, "not_found", "This resource doesn't exist or was deleted.")


def _now() -> datetime:
    return datetime.now(UTC)


def visible_resources(viewer: User | None) -> Select:
    """Published resources whose files passed, by active members, minus blocks."""
    query = (
        select(Resource)
        .join(Resource.author)
        .join(Resource.file)
        .where(
            Resource.status == "published",
            File.status == "available",
            User.status == "active",
        )
    )
    if viewer is not None:
        query = query.where(Resource.author_id.not_in(hidden_ids(viewer.id)))
    return query


def to_out(db: Session, resources: list[Resource], viewer: User | None) -> list[ResourceOut]:
    moderated = moderated_by(db, viewer)
    out = []
    for resource in resources:
        file = resource.file
        own = viewer is not None and resource.author_id == viewer.id
        published = resource.status == "published"
        available = file.status == "available"
        out.append(
            ResourceOut(
                id=resource.id,
                title=resource.title,
                body=resource.body,
                body_html=resource.body_html,
                category=resource.category,
                community=community_ref(resource.community),
                author=author_out(resource.author),
                status=resource.status,
                created_at=resource.created_at,
                edited_at=resource.edited_at,
                download_count=resource.download_count,
                file=FileOut(
                    name=file.name,
                    kind=file.kind,
                    size=file.size,
                    pages=file.pages,
                    width=file.width,
                    height=file.height,
                    status=file.status if file.status != "uploaded" else "checking",
                    virus_scanned=file.virus_scanned,
                    excerpt=file.excerpt if available else None,
                    problem=files.PROBLEMS.get(file.problem) if own and file.problem else None,
                ),
                viewer=ResourceViewer(
                    own=own,
                    moderate=published and not own and resource.community_id in moderated,
                    can_download=viewer is not None and published and available,
                ),
            )
        )
    return out


def _page(db: Session, query: Select, cursor: str | None, viewer: User | None) -> ResourcePage:
    if cursor:
        when, last_id = pagination.decode(cursor)
        query = query.where(
            or_(
                Resource.created_at < when,
                and_(Resource.created_at == when, Resource.id < last_id),
            )
        )
    found = list(
        db.scalars(
            query.order_by(Resource.created_at.desc(), Resource.id.desc()).limit(PAGE_SIZE + 1)
        ).unique()
    )
    more = len(found) > PAGE_SIZE
    found = found[:PAGE_SIZE]
    next_cursor = pagination.encode(found[-1].created_at, found[-1].id) if more else None
    return ResourcePage(items=to_out(db, found, viewer), next_cursor=next_cursor)


def library(
    db: Session,
    viewer: User | None,
    *,
    cursor: str | None = None,
    community: str | None = None,
    category: str | None = None,
    author: User | None = None,
) -> ResourcePage:
    if author is not None and viewer is not None and author.id == viewer.id:
        # Your own uploads, including ones still being checked or refused.
        query = select(Resource).where(
            Resource.author_id == viewer.id, Resource.status != "deleted"
        )
    else:
        query = visible_resources(viewer)
        if author is not None:
            query = query.where(Resource.author_id == author.id)
    if community:
        query = query.where(Resource.community_id == get_community(db, community).id)
    if category:
        query = query.where(Resource.category == category)
    return _page(db, query, cursor, viewer)


def get(db: Session, resource_id: uuid.UUID, viewer: User | None) -> Resource:
    resource = db.get(Resource, resource_id)
    if resource is None or resource.status == "deleted" or resource.author.status != "active":
        raise NOT_FOUND
    own = viewer is not None and resource.author_id == viewer.id
    if not own:
        if resource.status != "published" or resource.file.status != "available":
            raise NOT_FOUND
        if viewer is not None and blocked_either_way(db, viewer.id, resource.author_id):
            raise NOT_FOUND
    return resource


def create(db: Session, user: User, data: ResourceIn) -> Resource:
    joined = for_posting(db, user, data.community)
    file = files.attach(db, user, data.file_id)
    resource = Resource(
        author_id=user.id,
        community_id=joined.id if joined else None,
        file_id=file.id,
        title=data.title,
        body=data.body,
        body_html=render(data.body) if data.body else "",
        category=data.category,
        rights_confirmed_at=_now(),
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)
    db.refresh(file)  # the check may already have run (WORKER=inline)
    return resource


def _own(db: Session, resource_id: uuid.UUID, user: User) -> Resource:
    resource = get(db, resource_id, user)
    if resource.author_id != user.id:
        raise AppError(403, "not_allowed", "You can only change your own resources.")
    return resource


def edit(db: Session, resource_id: uuid.UUID, user: User, data: ResourceEdit) -> Resource:
    resource = _own(db, resource_id, user)
    if resource.status != "published":
        raise AppError(409, "not_editable", "This resource can't be changed.")
    resource.title, resource.category = data.title, data.category
    resource.body, resource.body_html = data.body, render(data.body) if data.body else ""
    resource.edited_at = _now()
    db.commit()
    return resource


def delete(db: Session, resource_id: uuid.UUID, user: User) -> None:
    """Deleting the file deletes the resource. A removed one stays, for its appeal."""
    resource = _own(db, resource_id, user)
    if resource.status == "removed":
        raise AppError(409, "not_editable", "A removed resource is kept while it can be appealed.")
    files.discard(db, resource.file)
    db.commit()


def download(db: Session, resource_id: uuid.UUID, user: User, *, inline: bool = False):
    """Where to send the browser: a short-lived storage link, or the local file."""
    resource = get(db, resource_id, user)
    file = resource.file
    if resource.status != "published" or file.status != "available":
        raise AppError(409, "not_available", "This file isn't available to download.")
    if inline and file.kind not in ("png", "jpeg"):
        raise AppError(404, "not_found", "Only images have a preview.")
    store = files.storage()
    link = store.link(
        file.storage_key, filename=file.name, content_type=file.content_type, inline=inline
    )
    if not inline:
        db.execute(
            update(Resource)
            .where(Resource.id == resource.id)
            .values(download_count=Resource.download_count + 1)
        )
        db.commit()
    if link is not None:
        return link, file
    return store.path(file.storage_key), file  # LocalStorage


def storage_out(db: Session, user: User | None) -> StorageOut:
    settings = get_settings()
    return StorageOut(
        used=files.used_bytes(db, user) if user else 0,
        quota=settings.upload_quota_bytes,
        max_file=settings.upload_max_bytes,
        enabled=settings.storage_backend != "none",
        virus_scanning=bool(settings.clamav_address),
    )
