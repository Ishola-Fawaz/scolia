import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, Computed, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

# Content states. "removed" is a moderation decision; "deleted" is the author's choice.
STATUSES = "status IN ('published', 'removed', 'deleted')"


class Post(Base):
    __tablename__ = "posts"
    __table_args__ = (
        CheckConstraint(STATUSES, name="status"),
        Index("ix_posts_feed", "created_at", "id"),
        Index("ix_posts_author_feed", "author_id", "created_at"),
        Index("ix_posts_search", "search", postgresql_using="gin"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    community_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("communities.id", ondelete="SET NULL"), index=True
    )
    body: Mapped[str] = mapped_column(Text)  # Markdown, as written
    body_html: Mapped[str] = mapped_column(Text)  # rendered and sanitised
    status: Mapped[str] = mapped_column(String(16), default="published", server_default="published")
    comment_count: Mapped[int] = mapped_column(default=0, server_default="0")
    insightful_count: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Kept up to date by PostgreSQL; never loaded unless asked for.
    search: Mapped[str] = mapped_column(
        TSVECTOR, Computed("to_tsvector('english', body)", persisted=True), deferred=True
    )

    author = relationship("User", lazy="joined")
    community = relationship("Community", lazy="joined")


class Comment(Base):
    __tablename__ = "comments"
    __table_args__ = (
        CheckConstraint(STATUSES, name="status"),
        CheckConstraint("depth BETWEEN 0 AND 2", name="depth"),
        Index("ix_comments_post_created", "post_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    post_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"))
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("comments.id", ondelete="CASCADE"), index=True
    )
    depth: Mapped[int] = mapped_column(default=0)  # 0 is a reply to the post; 2 is the deepest.
    body: Mapped[str] = mapped_column(Text)
    body_html: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="published", server_default="published")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    author = relationship("User", lazy="joined")
