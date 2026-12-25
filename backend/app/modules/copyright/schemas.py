import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, field_validator

from app.modules.auth.schemas import Email

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=2000)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


def _must_confirm(value: bool) -> bool:
    if not value:
        raise ValueError("Confirm this statement to continue.")
    return value


class NoticeIn(BaseModel):
    """A takedown notice. Anyone can send one; no account is needed (ARCHITECTURE.md 10.3)."""

    resource: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    claimant_name: Name
    claimant_email: Email
    relationship: Literal["owner", "agent"]
    work: Long
    good_faith: bool
    accurate: bool
    signature: Name

    _confirm = field_validator("good_faith", "accurate")(_must_confirm)


class NoticeReceipt(BaseModel):
    reference: str


class CounterNoticeIn(BaseModel):
    name: Name
    contact: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=500)]
    statement: Long
    good_faith: bool
    consent: bool  # to their details going to the rights holder, and to legal process

    _confirm = field_validator("good_faith", "consent")(_must_confirm)


class HandleIn(BaseModel):
    note: Note = ""


class NoticeResource(BaseModel):
    id: uuid.UUID
    title: str
    status: str  # published or removed
    uploader: str
    uploader_strikes: int


class CounterNoticeAdminOut(BaseModel):
    name: str
    contact: str
    statement: str
    created_at: datetime


class NoticeAdminOut(BaseModel):
    """A notice as admins see it: everything the rights holder sent."""

    id: uuid.UUID
    reference: str
    status: str
    created_at: datetime
    claimant_name: str
    claimant_email: str
    relationship: str
    work: str
    signature: str
    resource_title: str
    resource: NoticeResource | None  # None once the resource is deleted
    note: str | None
    handled_by: str | None
    handled_at: datetime | None
    counter_notice: CounterNoticeAdminOut | None
