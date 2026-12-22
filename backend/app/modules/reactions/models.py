import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Reaction(Base):
    """One reaction per person per post. "insightful" is the only kind for now."""

    __tablename__ = "reactions"
    __table_args__ = (CheckConstraint("kind IN ('insightful')", name="kind"),)

    post_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    kind: Mapped[str] = mapped_column(String(16), default="insightful")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
