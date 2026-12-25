import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

KINDS = (
    "post_reply",
    "comment_reply",
    "answer",
    "answer_accepted",
    "follow",
    # Moderation: always sent, and never from a named person.
    "content_removed",
    "appeal_upheld",
    "appeal_overturned",
    "copyright_removed",
    "copyright_restored",
)
MODERATION_KINDS = (
    "content_removed",
    "appeal_upheld",
    "appeal_overturned",
    "copyright_removed",
    "copyright_restored",
)


def _optional(table: str) -> Mapped[uuid.UUID | None]:
    # Deleting what a notification is about deletes the notification.
    return mapped_column(ForeignKey(f"{table}.id", ondelete="CASCADE"), index=True)


class Notification(Base):
    """Someone did something that involves you. Shown in the app only; never emailed."""

    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(f"kind IN {KINDS}", name="kind"),
        Index("ix_notifications_recipient_id_created_at", "recipient_id", "created_at"),
        Index("ix_notifications_unread", "recipient_id", postgresql_where=text("read_at IS NULL")),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    recipient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # None for moderation notices: moderators aren't named to the people they act on.
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(32))
    post_id: Mapped[uuid.UUID | None] = _optional("posts")
    comment_id: Mapped[uuid.UUID | None] = _optional("comments")
    question_id: Mapped[uuid.UUID | None] = _optional("questions")
    answer_id: Mapped[uuid.UUID | None] = _optional("answers")
    action_id: Mapped[uuid.UUID | None] = _optional("moderation_actions")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class NotificationPreference(Base):
    """Which kinds of notification someone wants. Without a row, they get all of them."""

    __tablename__ = "notification_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    replies: Mapped[bool] = mapped_column(default=True, server_default="true")
    answers: Mapped[bool] = mapped_column(default=True, server_default="true")
    accepted: Mapped[bool] = mapped_column(default=True, server_default="true")
    follows: Mapped[bool] = mapped_column(default=True, server_default="true")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
