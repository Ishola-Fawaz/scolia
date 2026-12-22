"""The job queue: work queued in the same transaction as the change that needs it.

A job is saved by the request's own commit, so it exists exactly when the change does:
no email for a sign-up that failed, and none lost because the process stopped after the
response. Workers claim due jobs with FOR UPDATE SKIP LOCKED, so any number of them can
share the queue, and a job whose worker dies runs again once its lease is over.
"""

import logging
import threading
import uuid
from collections.abc import Callable
from datetime import timedelta

from sqlalchemy import event, func, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_engine
from app.jobs.models import Job

logger = logging.getLogger("scolia.jobs")

MAX_ATTEMPTS = 5
# How long to wait after the 1st to 4th failed attempt. The 5th failure is final.
BACKOFF = (
    timedelta(seconds=30),
    timedelta(minutes=2),
    timedelta(minutes=10),
    timedelta(minutes=30),
)
LEASE = timedelta(minutes=5)  # longer than any job takes

Task = Callable[..., None]
_tasks: dict[str, Task] = {}
_wake = threading.Event()
_local = threading.local()


class Retry(Exception):  # noqa: N818  (it's an instruction, not an error)
    """Raised by a task that should be tried again later, for example when email is down."""


def task(name: str) -> Callable[[Task], Task]:
    """Register a function as the task called name. It gets a session and the payload."""

    def register(fn: Task) -> Task:
        _tasks[name] = fn
        return fn

    return register


def _load_tasks() -> None:
    import app.tasks  # noqa: F401, PLC0415  (registers every task; imported late to avoid cycles)


def enqueue(db: Session, name: str, **payload: str) -> None:
    """Add a job to the caller's transaction. It runs only if that transaction commits."""
    _load_tasks()
    if name not in _tasks:
        raise LookupError(f"No task named {name!r}.")
    db.add(Job(name=name, payload=payload))
    db.info["jobs_queued"] = True


@event.listens_for(Session, "after_commit")
def _after_commit(session: Session) -> None:
    if not session.info.pop("jobs_queued", False):
        return
    mode = get_settings().worker
    if mode == "inline":
        if not getattr(_local, "running", False):  # a job that queues another one
            run_due()
    elif mode == "thread":
        _wake.set()


@event.listens_for(Session, "after_rollback")
def _after_rollback(session: Session) -> None:
    session.info.pop("jobs_queued", None)


def wake() -> None:
    _wake.set()


def wait(seconds: float) -> None:
    """Sleep until there's new work in this process, or for at most seconds."""
    _wake.wait(seconds)
    _wake.clear()


def run_due(limit: int = 100) -> int:
    """Run jobs that are due, one at a time, up to limit. Returns how many ran."""
    _load_tasks()
    _local.running = True
    try:
        ran = 0
        while ran < limit and (claimed := _claim()) is not None:
            _run(*claimed)
            ran += 1
        return ran
    finally:
        _local.running = False


def seconds_until_next() -> float | None:
    """How long until the next queued job is due, or None when the queue is empty."""
    with Session(get_engine()) as db:
        wait_for = db.scalar(
            select(func.extract("epoch", func.min(Job.run_at) - func.now())).where(
                Job.status == "queued"
            )
        )
    return None if wait_for is None else max(0.0, float(wait_for))


def _claim() -> tuple[uuid.UUID, str, dict, int] | None:
    due = (
        select(Job.id)
        .where(Job.status == "queued", Job.run_at <= func.now())
        .order_by(Job.run_at)
        .limit(1)
        .with_for_update(skip_locked=True)
        .scalar_subquery()
    )
    with Session(get_engine()) as db:
        row = db.execute(
            update(Job)
            .where(Job.id == due)
            .values(attempts=Job.attempts + 1, run_at=func.now() + LEASE)
            .returning(Job.id, Job.name, Job.payload, Job.attempts)
            .execution_options(synchronize_session=False)
        ).one_or_none()
        db.commit()
    return None if row is None else (row.id, row.name, row.payload, row.attempts)


def _run(job_id: uuid.UUID, name: str, payload: dict, attempts: int) -> None:
    if attempts > MAX_ATTEMPTS:  # its worker kept stopping part-way through
        _record_failure(job_id, name, attempts, "Abandoned")
        return
    try:
        with Session(get_engine(), expire_on_commit=False) as db:
            _tasks[name](db, **payload)
            db.execute(
                update(Job)
                .where(Job.id == job_id)
                .values(status="done", finished_at=func.now(), last_error=None)
                .execution_options(synchronize_session=False)
            )
            db.commit()
    except Exception as exc:  # noqa: BLE001  (any failure is retried, then recorded)
        _record_failure(job_id, name, attempts, type(exc).__name__)


def _record_failure(job_id: uuid.UUID, name: str, attempts: int, error: str) -> None:
    final = attempts >= MAX_ATTEMPTS
    values: dict = {"last_error": error[:100]}
    if final:
        values |= {"status": "failed", "finished_at": func.now()}
    else:
        values["run_at"] = func.now() + BACKOFF[attempts - 1]
    with Session(get_engine()) as db:
        db.execute(
            update(Job)
            .where(Job.id == job_id)
            .values(**values)
            .execution_options(synchronize_session=False)
        )
        db.commit()
    log = logger.error if final else logger.warning
    log(
        "job failed",
        extra={"context": {"job": name, "attempt": attempts, "error": error, "final": final}},
    )
