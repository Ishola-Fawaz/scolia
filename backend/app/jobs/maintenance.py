"""Hourly clean-up of records nobody needs any more."""

import logging
import time
from datetime import timedelta

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_engine

logger = logging.getLogger("scolia.jobs")

EVERY_SECONDS = 3600
_LOCK = (2, 1)  # advisory lock: one clean-up at a time across workers
_last_run: float | None = None


def run_if_due() -> None:
    global _last_run  # noqa: PLW0603  (one clean-up clock per process)
    now = time.monotonic()
    if _last_run is not None and now - _last_run < EVERY_SECONDS:
        return
    run()
    _last_run = now


def run() -> dict[str, int]:
    """Delete expired sessions and links, old jobs, rate-limit records, notifications and
    uploads that were never used, and erase accounts closed more than 30 days ago."""
    # Imported here: the models import modules that queue jobs.
    from app.core.rate_limit import RateLimitHit  # noqa: PLC0415
    from app.jobs.models import Job  # noqa: PLC0415
    from app.modules.accounts.service import erase_due  # noqa: PLC0415
    from app.modules.files.service import clean_up as clean_up_uploads  # noqa: PLC0415
    from app.modules.notifications.models import Notification  # noqa: PLC0415
    from app.modules.users.models import AccountToken, AuthSession  # noqa: PLC0415

    now = func.now()
    deletions = {
        "sessions": delete(AuthSession).where(AuthSession.expires_at < now),
        "links": delete(AccountToken).where(AccountToken.expires_at < now - timedelta(days=1)),
        "jobs": delete(Job).where(
            or_(
                and_(Job.status == "done", Job.finished_at < now - timedelta(days=7)),
                and_(Job.status == "failed", Job.finished_at < now - timedelta(days=30)),
            )
        ),
        "rate_limit_hits": delete(RateLimitHit).where(RateLimitHit.at < now - timedelta(days=1)),
        "notifications": delete(Notification).where(
            Notification.read_at < now - timedelta(days=180)
        ),
    }
    with Session(get_engine()) as db:
        if not db.scalar(select(func.pg_try_advisory_xact_lock(*_LOCK))):
            return {}  # another worker is already cleaning up
        removed = {
            name: db.execute(statement.execution_options(synchronize_session=False)).rowcount
            for name, statement in deletions.items()
        }
        db.commit()
        removed["uploads"] = clean_up_uploads(db)
        # Each erasure is its own transaction, so one that fails can't undo the rest.
        removed["accounts_erased"] = erase_due(db)
    logger.info("clean-up", extra={"context": removed})
    return removed
