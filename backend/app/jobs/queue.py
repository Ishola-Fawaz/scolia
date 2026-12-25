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

QUEUES = ("default", "files")
Task = Callable[..., None]
_tasks: dict[str, Task] = {}
_queues: dict[str, str] = {}
_wake = {name: threading.Event() for name in QUEUES}
_local = threading.local()


class Retry(Exception):  # noqa: N818  (it's an instruction, not an error)
    """Raised by a task that should be tried again later, for example when email is down."""


def task(name: str, queue: str = "default") -> Callable[[Task], Task]:
    """Register a function as the task called name, run from the given queue. It gets a
    session and the payload."""
    if queue not in QUEUES:
        raise ValueError(f"No queue named {queue!r}.")

    def register(fn: Task) -> Task:
        _tasks[name] = fn
        _queues[name] = queue
        return fn

    return register


def _load_tasks() -> None:
    import app.tasks  # noqa: F401, PLC0415  (registers every task; imported late to avoid cycles)


def enqueue(db: Session, name: str, **payload: str) -> None:
    """Add a job to the caller's transaction. It runs only if that transaction commits."""
    _load_tasks()
    if name not in _tasks:
        raise LookupError(f"No task named {name!r}.")
    queue = _queues[name]
    db.add(Job(name=name, queue=queue, payload=payload))
    db.info.setdefault("jobs_queued", set()).add(queue)


@event.listens_for(Session, "after_commit")
def _after_commit(session: Session) -> None:
    queues = session.info.pop("jobs_queued", None)
    if not queues:
        return
    mode = get_settings().worker
    if mode == "inline":
        if not getattr(_local, "running", False):  # a job that queues another one
            run_due()
    elif mode == "thread":
        for queue in queues:
            _wake[queue].set()


@event.listens_for(Session, "after_rollback")
def _after_rollback(session: Session) -> None:
    session.info.pop("jobs_queued", None)


def wake() -> None:
    for event_ in _wake.values():
        event_.set()


def wait(seconds: float, queue: str = "default") -> None:
    """Sleep until there's new work for the queue in this process, or for at most seconds."""
    _wake[queue].wait(seconds)
    _wake[queue].clear()


def run_due(limit: int = 100, queue: str | None = None) -> int:
    """Run jobs that are due, one at a time, up to limit: from one queue, or from all of
    them. Returns how many ran."""
    _load_tasks()
    _local.running = True
    try:
        ran = 0
        while ran < limit and (claimed := _claim(queue)) is not None:
            _run(*claimed)
            ran += 1
        return ran
    finally:
        _local.running = False


def seconds_until_next(queue: str | None = None) -> float | None:
    """How long until the next queued job is due, or None when the queue is empty."""
    query = select(func.extract("epoch", func.min(Job.run_at) - func.now())).where(
        Job.status == "queued"
    )
    if queue is not None:
        query = query.where(Job.queue == queue)
    with Session(get_engine()) as db:
        wait_for = db.scalar(query)
    return None if wait_for is None else max(0.0, float(wait_for))


def _claim(queue: str | None = None) -> tuple[uuid.UUID, str, dict, int] | None:
    due = select(Job.id).where(Job.status == "queued", Job.run_at <= func.now())
    if queue is not None:
        due = due.where(Job.queue == queue)
    due = due.order_by(Job.run_at).limit(1).with_for_update(skip_locked=True).scalar_subquery()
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
