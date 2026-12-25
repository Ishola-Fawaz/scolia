import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, field_validator

from app.modules.communities.schemas import CommunityRef
from app.modules.posts.schemas import AuthorOut

TITLE_MIN, TITLE_MAX = 3, 200
BODY_MAX = 5000

Category = Literal["notes", "slides", "past_questions", "paper", "dataset", "other"]
Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=TITLE_MIN, max_length=TITLE_MAX)
]
Body = Annotated[str, StringConstraints(strip_whitespace=True, max_length=BODY_MAX)]


class UploadOut(BaseModel):
    """A stored upload, waiting to become part of a resource."""

    id: uuid.UUID
    name: str
    size: int


class ResourceIn(BaseModel):
    file_id: uuid.UUID
    title: Title
    body: Body = ""
    category: Category
    community: str | None = None  # slug of a community the uploader joined
    rights_confirmed: bool

    @field_validator("rights_confirmed")
    @classmethod
    def _confirmed(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Confirm you have the right to share this file.")
        return value


class ResourceEdit(BaseModel):
    title: Title
    body: Body = ""
    category: Category


class FileOut(BaseModel):
    name: str
    kind: str | None
    size: int
    pages: int | None
    width: int | None
    height: int | None
    status: Literal["checking", "available", "rejected", "quarantined"]
    # True once ClamAV has scanned it. Without a scanner, files get Scolia's own checks only.
    virus_scanned: bool
    excerpt: str | None
    problem: str | None  # why it was refused; shown to the uploader only


class ResourceViewer(BaseModel):
    own: bool = False
    moderate: bool = False  # the viewer moderates its community, so can remove it
    can_download: bool = False


class ResourceOut(BaseModel):
    id: uuid.UUID
    title: str
    body: str
    body_html: str
    category: Category
    community: CommunityRef | None
    author: AuthorOut
    status: str
    created_at: datetime
    edited_at: datetime | None
    download_count: int
    file: FileOut
    viewer: ResourceViewer


class ResourcePage(BaseModel):
    items: list[ResourceOut]
    next_cursor: str | None


class StorageOut(BaseModel):
    """How much of their storage the signed-in member uses, and their limits."""

    used: int
    quota: int
    max_file: int
    enabled: bool
    virus_scanning: bool
