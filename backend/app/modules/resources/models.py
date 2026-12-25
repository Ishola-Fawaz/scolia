import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, Computed, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.modules.posts.models import STATUSES

CATEGORIES = ("notes", "slides", "past_questions", "paper", "dataset", "other")


class Resource(Base):
    """A file someone shares in the library, with a title and a description."""

    __tablename__ = "resources"
    __table_args__ = (
        CheckConstraint(STATUSES, name="status"),
        CheckConstraint(f"category IN {CATEGORIES}", name="category"),
        Index("ix_resources_created", "created_at", "id"),
        Index("ix_resources_search", "search", postgresql_using="gin"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    author_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    community_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("communities.id", ondelete="SET NULL"), index=True
    )
    # Deleting the file deletes the resource.
    file_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("files.id", ondelete="CASCADE"), unique=True
    )
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)  # the description, in Markdown
    body_html: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(16), default="published", server_default="published")
    download_count: Mapped[int] = mapped_column(default=0, server_default="0")
    # When the uploader confirmed they have the right to share it (ARCHITECTURE.md 10.3).
    rights_confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Titles weigh more than descriptions. The file's own text isn't indexed (ARCHITECTURE.md 19).
    search: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed(
            "setweight(to_tsvector('english', title), 'A') || "
            "setweight(to_tsvector('english', body), 'B')",
            persisted=True,
        ),
        deferred=True,
    )

    author = relationship("User", lazy="joined")
    community = relationship("Community", lazy="joined")
    file = relationship("File", lazy="joined")
