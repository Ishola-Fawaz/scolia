"""Admin commands. Example: python -m app.cli set-role ada moderator"""

import argparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (registers every table)
from app.core.database import get_engine
from app.modules.profiles.models import Profile


def set_role(username: str, role: str) -> None:
    with Session(get_engine()) as db:
        profile = db.scalar(select(Profile).where(Profile.username == username.lower()))
        if profile is None:
            raise SystemExit(f"No profile named {username!r}.")
        profile.user.role = role
        db.commit()
        print(f"@{profile.username} is now {role}.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    role = commands.add_parser("set-role", help="Make someone a member, moderator or admin.")
    role.add_argument("username")
    role.add_argument("role", choices=["member", "moderator", "admin"])
    args = parser.parse_args()
    set_role(args.username, args.role)


if __name__ == "__main__":
    main()
