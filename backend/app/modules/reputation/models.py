import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ReputationEvent(Base):
    """Append-only: each row is one reason someone's reputation changed.

    Undoing something (a vote withdrawn, content removed) deletes its events and
    adjusts the total, so the log always explains the total exactly.
    """

    __tablename__ = "reputation_events"
    __table_args__ = (
        Index("ix_reputation_events_source", "source_type", "source_id"),
        Index("ix_reputation_events_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(32))  # e.g. answer_accepted, question_upvoted
    points: Mapped[int]
    source_type: Mapped[str] = mapped_column(String(16))  # question or answer
    source_id: Mapped[uuid.UUID]
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UserReputation(Base):
    """The materialised total, kept in step with the events."""

    __tablename__ = "user_reputation"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    total: Mapped[int] = mapped_column(default=0, server_default="0")
