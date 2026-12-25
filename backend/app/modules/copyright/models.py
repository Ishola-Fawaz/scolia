import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class CopyrightNotice(Base):
    """A rights holder asking for a resource to be taken down (ARCHITECTURE.md 10.3).

    Kept after the resource and its uploader are gone: it's the record of why a file was
    removed and blocked.
    """

    __tablename__ = "copyright_notices"
    __table_args__ = (
        CheckConstraint("relationship IN ('owner', 'agent')", name="relationship"),
        # open: waiting for an admin. actioned: taken down. rejected: not acted on.
        # restored: taken down, then put back (a counter-notice, or a mistake).
        CheckConstraint("status IN ('open', 'actioned', 'rejected', 'restored')", name="status"),
        Index("ix_copyright_notices_status_created", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    resource_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("resources.id", ondelete="SET NULL"), index=True
    )
    resource_title: Mapped[str] = mapped_column(String(200))  # as it was when reported
    claimant_name: Mapped[str] = mapped_column(String(200))
    claimant_email: Mapped[str] = mapped_column(String(254))
    relationship: Mapped[str] = mapped_column(String(16))
    work: Mapped[str] = mapped_column(String(2000))  # the copyrighted work
    signature: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(16), default="open", server_default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    handled_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    handled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(String(500))
    # The takedown, in the moderation log. Its decision page shows the uploader the notice.
    action_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("moderation_actions.id", ondelete="SET NULL"), index=True
    )


class CounterNotice(Base):
    """The uploader saying a takedown was a mistake. A copy goes to the rights holder."""

    __tablename__ = "counter_notices"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    notice_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("copyright_notices.id", ondelete="CASCADE"), unique=True
    )
    uploader_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    name: Mapped[str] = mapped_column(String(200))
    contact: Mapped[str] = mapped_column(String(500))  # postal address or phone number
    statement: Mapped[str] = mapped_column(String(2000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CopyrightStrike(Base):
    """One upheld notice against a member. Strikes first stop uploads, then suspend."""

    __tablename__ = "copyright_strikes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    notice_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("copyright_notices.id", ondelete="CASCADE"), unique=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
