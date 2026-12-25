import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.modules.auth.schemas import Email

Note = Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=500)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=1000)]
ContentType = Literal["post", "comment", "question", "answer", "resource"]


class ReportIn(BaseModel):
    target_type: Literal["post", "comment", "question", "answer", "resource", "user"]
    target_id: uuid.UUID | None = None  # everything except users
    username: str | None = None  # users
    # underage: an account that seems to belong to someone under 16 (ARCHITECTURE.md 10.2).
    reason: Literal["spam", "harassment", "off_topic", "misinformation", "underage", "other"]
    details: Note = None


class ReportOut(BaseModel):
    id: uuid.UUID
    target_type: str
    target_id: uuid.UUID
    reason: str
    details: str | None
    created_at: datetime
    reporter: str
    # What a moderator needs to decide, without opening another page.
    target_author: str | None
    target_excerpt: str | None
    target_status: str
    post_id: uuid.UUID | None
    question_id: uuid.UUID | None = None
    resource_id: uuid.UUID | None = None
    open_reports_on_target: int


class ResolveIn(BaseModel):
    # close: erase an account that belongs to someone under 16.
    action: Literal["remove", "suspend", "close", "dismiss"]
    note: Note = None


class RemovalIn(BaseModel):
    """A community's moderator removing something posted in it."""

    target_type: ContentType
    target_id: uuid.UUID
    note: Note = None  # the rule it broke, shown to its author


class AppealIn(BaseModel):
    reason: Reason


class SuspensionAppealIn(BaseModel):
    """A suspended member can't sign in, so they prove who they are with their password."""

    email: Email
    password: str = Field(max_length=1024)
    reason: Reason


class AppealOut(BaseModel):
    status: str  # open, upheld or overturned
    reason: str
    created_at: datetime
    decision_note: str | None
    decided_at: datetime | None


class CounterNoticeOut(BaseModel):
    created_at: datetime


class CopyrightDecision(BaseModel):
    """What the uploader of a resource taken down after a copyright notice is told."""

    claimant: str  # who sent the notice; their email address stays private
    work: str  # the work they say was copied
    counter_notice: CounterNoticeOut | None
    restored: bool
    can_counter: bool


class DecisionOut(BaseModel):
    """A moderation decision, as the member it affects sees it."""

    id: uuid.UUID
    action: str
    target_type: str
    excerpt: str | None  # what was removed, so they know which post it was
    note: str | None
    community: str | None  # the community whose moderators decided, if not Scolia's
    created_at: datetime
    can_appeal: bool
    appeal: AppealOut | None
    copyright: CopyrightDecision | None = None  # for takedowns only


class AppealQueueItem(BaseModel):
    id: uuid.UUID
    reason: str
    created_at: datetime
    appellant: str | None
    decision: DecisionOut
    decided_by: str | None  # the moderator whose decision is appealed
    # A moderator can't review an appeal against their own decision.
    own_decision: bool


class AppealDecisionIn(BaseModel):
    outcome: Literal["upheld", "overturned"]
    note: Note = None


class LogEntry(BaseModel):
    id: uuid.UUID
    created_at: datetime
    action: str
    moderator: str | None  # None once the moderator's account is erased
    community: str | None
    target_type: str
    target_id: uuid.UUID
    target_summary: str | None
    note: str | None
    report_reason: str | None
    appeal: AppealOut | None


class LogPage(BaseModel):
    items: list[LogEntry]
    next_cursor: str | None
