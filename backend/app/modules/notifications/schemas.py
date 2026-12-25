import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.modules.posts.schemas import AuthorOut

Kind = Literal[
    "post_reply",
    "comment_reply",
    "answer",
    "answer_accepted",
    "follow",
    "content_removed",
    "appeal_upheld",
    "appeal_overturned",
    "copyright_removed",
    "copyright_restored",
]


class NotificationOut(BaseModel):
    id: uuid.UUID
    kind: Kind
    created_at: datetime
    read: bool
    actor: AuthorOut | None  # None for moderation notices
    post_id: uuid.UUID | None = None
    comment_id: uuid.UUID | None = None
    question_id: uuid.UUID | None = None
    answer_id: uuid.UUID | None = None
    # The opening words of the reply, or the question's title.
    excerpt: str | None = None
    # Moderation notices: the decision, and what it was about (post, comment, question,
    # answer or user).
    action_id: uuid.UUID | None = None
    target_type: str | None = None


class NotificationPage(BaseModel):
    items: list[NotificationOut]
    next_cursor: str | None


class NotificationStatus(BaseModel):
    """Whether there's anything new: a yes or no, never a count (design principle 4)."""

    new: bool


class Preferences(BaseModel):
    replies: bool = True
    answers: bool = True
    accepted: bool = True
    follows: bool = True
