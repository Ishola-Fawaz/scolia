"""Admin commands.

python -m app.cli set-role ada moderator
python -m app.cli send-test-email you@example.org
python -m app.cli jobs
python -m app.cli retry-failed-jobs
"""

import argparse

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (registers every table)
from app.core.config import get_settings
from app.core.database import get_engine
from app.integrations.email import send_email
from app.jobs.models import Job
from app.modules.profiles.models import Profile


def set_role(username: str, role: str) -> None:
    with Session(get_engine()) as db:
        profile = db.scalar(select(Profile).where(Profile.username == username.lower()))
        if profile is None:
            raise SystemExit(f"No profile named {username!r}.")
        profile.user.role = role
        db.commit()
        print(f"@{profile.username} is now {role}.")


def send_test_email(to: str) -> None:
    settings = get_settings()
    if settings.email_backend == "console":
        print("EMAIL_BACKEND is console, so the email goes to the log, not the inbox.")
    subject = "Scolia test email"
    body = f"This is a test email from Scolia ({settings.environment}). Email works."
    if not send_email(to, subject, body):
        raise SystemExit("Sending failed. The log above says why.")
    print(f"Sent to {to}.")


def show_jobs() -> None:
    with Session(get_engine()) as db:
        rows = db.execute(
            select(Job.status, Job.name, func.count(), func.max(Job.last_error))
            .group_by(Job.status, Job.name)
            .order_by(Job.status, Job.name)
        ).all()
    if not rows:
        print("No jobs.")
    for status, name, count, error in rows:
        print(f"{status:<7} {name:<28} {count:>5}" + (f"  last error: {error}" if error else ""))


def retry_failed_jobs() -> None:
    with Session(get_engine()) as db:
        count = db.execute(
            update(Job)
            .where(Job.status == "failed")
            .values(status="queued", attempts=0, run_at=func.now(), finished_at=None)
        ).rowcount
        db.commit()
    print(f"Queued {count} failed job(s) again. The worker runs them next.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    role = commands.add_parser("set-role", help="Make someone a member, moderator or admin.")
    role.add_argument("username")
    role.add_argument("role", choices=["member", "moderator", "admin"])
    test = commands.add_parser("send-test-email", help="Check the email settings.")
    test.add_argument("to")
    commands.add_parser("jobs", help="Count background jobs by status.")
    commands.add_parser("retry-failed-jobs", help="Run failed jobs again, from the start.")
    args = parser.parse_args()
    if args.command == "set-role":
        set_role(args.username, args.role)
    elif args.command == "send-test-email":
        send_test_email(args.to)
    elif args.command == "jobs":
        show_jobs()
    else:
        retry_failed_jobs()


if __name__ == "__main__":
    main()
