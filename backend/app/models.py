"""Imports every model, so SQLAlchemy relationships and Alembic see all tables."""

from app.modules.profiles.models import Interest, Profile, profile_interests
from app.modules.users.models import AccountToken, AuthSession, PolicyAcceptance, User

__all__ = [
    "AccountToken",
    "AuthSession",
    "Interest",
    "PolicyAcceptance",
    "Profile",
    "User",
    "profile_interests",
]
