import threading
import time
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app import worker
from app.core.config import get_settings
from app.core.database import get_engine
from app.core.exceptions import AppError
from app.core.rate_limit import RateLimitHit, limit
from app.jobs import maintenance, queue
from app.jobs.models import Job
from app.jobs.queue import Retry, enqueue, task
from app.main import create_app
from app.modules.notifications.models import Notification
from app.modules.users.models import AccountToken, AuthSession, User
from tests.conftest import link_token
from tests.helpers import register

pytestmark = pytest.mark.usefixtures("db_tables")

ran: list[str] = []


@task("test.record")
def _record(db: Session, value: str) -> None:
    ran.append(value)


@task("test.flaky")
def _flaky(db: Session, value: str) -> None:
    raise Retry("not yet")


@pytest.fixture(autouse=True)
def _clear_ran():
    ran.clear()


def jobs() -> list[Job]:
    with Session(get_engine()) as db:
        return list(db.scalars(select(Job).order_by(Job.created_at)))


def make_due() -> None:
    """Pretend the wait before a retry is over."""
    with Session(get_engine()) as db:
        db.execute(update(Job).where(Job.status == "queued").values(run_at=func.now()))
        db.commit()


def test_a_job_runs_only_if_its_transaction_commits() -> None:
    with Session(get_engine()) as db:
        enqueue(db, "test.record", value="rolled back")
        db.rollback()
    assert ran == [] and jobs() == []

    with Session(get_engine()) as db:
        enqueue(db, "test.record", value="committed")
        db.commit()  # WORKER=inline in tests: it runs straight after the commit
    assert ran == ["committed"]
    [job] = jobs()
    assert job.status == "done" and job.attempts == 1 and job.finished_at is not None


def test_unknown_tasks_are_refused() -> None:
    with Session(get_engine()) as db, pytest.raises(LookupError):
        enqueue(db, "test.nothing", value="x")


def test_failures_back_off_then_give_up(caplog) -> None:
    with Session(get_engine()) as db:
        enqueue(db, "test.flaky", value="secret payload")
        db.commit()
    [job] = jobs()
    assert job.status == "queued" and job.attempts == 1 and job.last_error == "Retry"
    wait = (job.run_at - datetime.now(UTC)).total_seconds()
    assert 20 < wait <= 30  # the first wait is 30 seconds
    assert queue.run_due() == 0  # not due yet

    for attempt in range(2, queue.MAX_ATTEMPTS + 1):
        make_due()
        assert queue.run_due() == 1
        assert jobs()[0].attempts == attempt
    [job] = jobs()
    assert job.status == "failed" and job.finished_at is not None
    final = [r for r in caplog.records if r.getMessage() == "job failed"][-1]
    assert final.context == {"job": "test.flaky", "attempt": 5, "error": "Retry", "final": True}
    assert "secret payload" not in caplog.text


def test_a_job_whose_worker_stopped_runs_again_after_its_lease() -> None:
    with Session(get_engine()) as db:
        db.add(Job(name="test.record", payload={"value": "again"}))
        db.commit()
    claimed = queue._claim()  # a worker takes it, then stops before running it
    assert claimed is not None and ran == []
    assert queue.run_due() == 0  # leased to that worker for 5 minutes
    make_due()
    assert queue.run_due() == 1 and ran == ["again"]


def test_emails_are_queued_with_ids_only_and_retried_with_a_fresh_link(monkeypatch, outbox) -> None:
    attempts: list[str] = []

    def down_once(to: str, subject: str, body: str) -> bool:
        attempts.append(body)
        if len(attempts) == 1:
            return False  # the provider is down
        outbox.append({"to": to, "subject": subject, "body": body})
        return True

    monkeypatch.setattr("app.modules.auth.service.send_email", down_once)
    client = TestClient(create_app())
    assert register(client, "ada@example.com").status_code == 202
    [job] = jobs()
    assert job.name == "auth.verify_email" and list(job.payload) == ["user_id"]
    assert "@" not in str(job.payload) and job.status == "queued" and outbox == []

    make_due()
    assert queue.run_due() == 1 and len(outbox) == 1
    first_link, second_link = (link_token({"body": body}) for body in attempts)
    assert first_link != second_link
    assert client.post("/api/v1/auth/verify-email", json={"token": first_link}).status_code == 400
    verified = client.post("/api/v1/auth/verify-email", json={"token": second_link})
    assert verified.status_code == 200


def test_the_worker_thread_runs_jobs_as_soon_as_they_are_queued(monkeypatch) -> None:
    monkeypatch.setenv("WORKER", "thread")
    get_settings.cache_clear()
    worker.start_thread()
    try:
        with Session(get_engine()) as db:
            enqueue(db, "test.record", value="woken")
            db.commit()
        deadline = time.monotonic() + 10
        while not ran and time.monotonic() < deadline:
            time.sleep(0.05)
        assert ran == ["woken"]
    finally:
        worker.stop_thread()
        get_settings.cache_clear()
    assert not worker._thread.is_alive()


def test_clean_up_removes_only_old_records() -> None:
    now = datetime.now(UTC)
    with Session(get_engine()) as db:
        user = User(email="ada@example.com", password_hash="x", age_confirmed_at=now)
        other = User(email="bea@example.com", password_hash="x", age_confirmed_at=now)
        db.add_all([user, other])
        db.flush()

        def session(expires: datetime) -> AuthSession:
            return AuthSession(
                user_id=user.id, token_hash=uuid.uuid4().hex, csrf_token="x", expires_at=expires
            )

        def link(expires: datetime) -> AccountToken:
            return AccountToken(
                user_id=user.id,
                purpose="verify_email",
                token_hash=uuid.uuid4().hex,
                expires_at=expires,
            )

        def job(status: str, age: timedelta) -> Job:
            return Job(name="test.record", payload={}, status=status, finished_at=now - age)

        def note(read: timedelta | None) -> Notification:
            return Notification(
                recipient_id=user.id,
                actor_id=other.id,
                kind="follow",
                read_at=None if read is None else now - read,
                created_at=now - timedelta(days=400),
            )

        db.add_all(
            [
                session(now - timedelta(minutes=1)),
                session(now + timedelta(days=1)),
                link(now - timedelta(days=2)),
                link(now + timedelta(hours=1)),
                job("done", timedelta(days=8)),
                job("done", timedelta(days=1)),
                job("failed", timedelta(days=31)),
                job("failed", timedelta(days=8)),
                RateLimitHit(key_hash="a" * 64, at=now - timedelta(days=2)),
                RateLimitHit(key_hash="a" * 64, at=now),
                note(read=timedelta(days=200)),
                note(read=timedelta(days=10)),
                note(read=None),
            ]
        )
        db.commit()

    removed = maintenance.run()
    assert removed == {
        "sessions": 1,
        "links": 1,
        "jobs": 2,
        "rate_limit_hits": 1,
        "notifications": 1,
        "uploads": 0,
        "accounts_erased": 0,
    }
    assert maintenance.run() == dict.fromkeys(removed, 0)


def test_rate_limits_are_shared_and_kept_hashed() -> None:
    for _ in range(3):
        limit("login:ada@example.com", 3, 60)
    with pytest.raises(AppError) as blocked:
        limit("login:ada@example.com", 3, 60)
    assert blocked.value.status_code == 429
    limit("login:bea@example.com", 3, 60)  # other keys have their own count

    with Session(get_engine()) as db:
        stored = list(db.scalars(select(RateLimitHit.key_hash)))
        assert len(stored) == 4 and not any("@" in key for key in stored)
        # Attempts older than the window no longer count.
        db.execute(update(RateLimitHit).values(at=func.now() - timedelta(minutes=2)))
        db.commit()
    limit("login:ada@example.com", 3, 60)


def test_two_requests_cant_both_take_the_last_attempt() -> None:
    allowed: list[bool] = []
    start = threading.Barrier(6)

    def attempt() -> None:
        start.wait()
        try:
            limit("register:203.0.113.9", 1, 60)
            allowed.append(True)
        except AppError:
            allowed.append(False)

    threads = [threading.Thread(target=attempt) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(allowed) == [False] * 5 + [True]


def test_cli_lists_jobs_and_retries_failed_ones(capsys) -> None:
    from app import cli

    cli.show_jobs()
    assert capsys.readouterr().out == "No jobs.\n"
    with Session(get_engine()) as db:
        db.add(
            Job(
                name="test.record",
                payload={"value": "retried"},
                status="failed",
                attempts=5,
                last_error="Retry",
                finished_at=datetime.now(UTC),
            )
        )
        db.commit()
    cli.show_jobs()
    listed = capsys.readouterr().out.split()
    assert listed == ["failed", "test.record", "1", "last", "error:", "Retry"]

    cli.retry_failed_jobs()
    assert "Queued 1 failed job(s) again" in capsys.readouterr().out
    [job] = jobs()
    assert job.status == "queued" and job.attempts == 0 and job.finished_at is None
    assert queue.run_due() == 1 and ran == ["retried"]
