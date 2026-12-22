"""Rate limits, counted in PostgreSQL so they hold across restarts and API processes.

Each allowed attempt is one row, and a limit counts its key's rows inside the window.
Keys are stored hashed, because some contain email addresses. The worker deletes old rows.
"""

import hashlib
from datetime import datetime, timedelta

from sqlalchemy import BigInteger, DateTime, Identity, Index, String, func, insert, select
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, get_engine
from app.core.exceptions import AppError

_LOCKS = 1  # advisory-lock namespace for rate limits


class RateLimitHit(Base):
    __tablename__ = "rate_limit_hits"
    __table_args__ = (Index("ix_rate_limit_hits_key_hash_at", "key_hash", "at"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    key_hash: Mapped[str] = mapped_column(String(64))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


def limit(key: str, max_hits: int, per_seconds: int) -> None:
    """Allow at most max_hits attempts per key in any per_seconds window."""
    key_hash = hashlib.sha256(key.encode()).hexdigest()
    with get_engine().begin() as connection:
        # One check per key at a time, so two requests can't both take the last attempt.
        connection.execute(select(func.pg_advisory_xact_lock(_LOCKS, func.hashtext(key_hash))))
        hits = connection.scalar(
            select(func.count())
            .select_from(RateLimitHit)
            .where(
                RateLimitHit.key_hash == key_hash,
                RateLimitHit.at > func.now() - timedelta(seconds=per_seconds),
            )
        )
        if hits >= max_hits:
            raise AppError(
                429, "rate_limited", "Too many attempts. Wait a few minutes and try again."
            )
        connection.execute(insert(RateLimitHit).values(key_hash=key_hash))
