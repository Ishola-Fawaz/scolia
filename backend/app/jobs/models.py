import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, String, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Job(Base):
    """One piece of work to do after a request, such as sending an email.

    The payload holds only IDs, never email addresses or links: a job looks up what it
    needs when it runs. Finished jobs are kept for a week, failed ones for a month.
    """

    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint("status IN ('queued', 'done', 'failed')", name="status"),
        Index("ix_jobs_due", "queue", "run_at", postgresql_where=text("status = 'queued'")),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(64))
    # "default" for email and the like; "files" for checking uploads, which can take a while
    # and so get their own worker (docs/adr/0005-resource-library.md).
    queue: Mapped[str] = mapped_column(String(16), default="default", server_default="default")
    payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(16), default="queued", server_default="queued")
    attempts: Mapped[int] = mapped_column(default=0, server_default="0")
    # When the job may next run. Claiming a job moves this forward by the lease, so a job
    # whose worker died runs again once the lease is over.
    run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_error: Mapped[str | None] = mapped_column(String(100))  # the error's type only
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
