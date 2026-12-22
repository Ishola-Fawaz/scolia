import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

Note = Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=500)]


class ReportIn(BaseModel):
    target_type: Literal["post", "comment", "question", "answer", "user"]
    target_id: uuid.UUID | None = None  # everything except users
    username: str | None = None  # users
    reason: Literal["spam", "harassment", "off_topic", "misinformation", "other"]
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
    open_reports_on_target: int


class ResolveIn(BaseModel):
    action: Literal["remove", "suspend", "dismiss"]
    note: Note = None
