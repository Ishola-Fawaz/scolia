"""Admin commands.

python -m app.cli set-role ada moderator
python -m app.cli send-test-email you@example.org
"""

import argparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (registers every table)
from app.core.config import get_settings
from app.core.database import get_engine
from app.integrations.email import send_email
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


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    role = commands.add_parser("set-role", help="Make someone a member, moderator or admin.")
    role.add_argument("username")
    role.add_argument("role", choices=["member", "moderator", "admin"])
    test = commands.add_parser("send-test-email", help="Check the email settings.")
    test.add_argument("to")
    args = parser.parse_args()
    if args.command == "set-role":
        set_role(args.username, args.role)
    else:
        send_test_email(args.to)


if __name__ == "__main__":
    main()
