import uuid
from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

# uploading:   being written to storage
# uploaded:    stored, not yet part of a resource (cleaned up after an hour)
# checking:    waiting for the checks and, when it's set up, the virus scan
# available:   passed; others can download it
# rejected:    failed a check, such as macros or a file removed for copyright; deleted from storage
# quarantined: the virus scan found something, or the file couldn't be read; kept, never served
STATUSES = ("uploading", "uploaded", "checking", "available", "rejected", "quarantined")


class File(Base):
    """An uploaded file. Every upload goes through this table, so one set of checks, one
    quota and one clean-up apply everywhere (docs/ARCHITECTURE.md 6.1)."""

    __tablename__ = "files"
    __table_args__ = (
        CheckConstraint(f"status IN {STATUSES}", name="status"),
        Index("ix_files_status_created", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # files/<32 hex digits>: made by the API, never from the file's name.
    storage_key: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(200))  # as uploaded, cleaned of paths
    kind: Mapped[str | None] = mapped_column(String(16))  # from its contents, once checked
    content_type: Mapped[str] = mapped_column(String(100))
    size: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(16), default="uploading")
    problem: Mapped[str | None] = mapped_column(String(32))  # why it was rejected
    virus_scanned: Mapped[bool] = mapped_column(default=False, server_default="false")
    pages: Mapped[int | None]  # pages, slides or sheets
    width: Mapped[int | None]
    height: Mapped[int | None]
    excerpt: Mapped[str | None] = mapped_column(Text)  # the start of its text, as a preview
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BlockedFile(Base):
    """A file removed after a copyright notice. The same bytes can't be uploaded again."""

    __tablename__ = "blocked_files"

    sha256: Mapped[str] = mapped_column(String(64), primary_key=True)
    notice_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("copyright_notices.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
