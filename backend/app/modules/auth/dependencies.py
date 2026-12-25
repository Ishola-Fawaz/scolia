"""Who is making the request. State-changing requests from a session need its CSRF token."""

import hmac
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.security import hash_token
from app.modules.users.models import AuthSession, User

SESSION_COOKIE = "scolia_session"
CSRF_HEADER = "X-CSRF-Token"
_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

Db = Annotated[Session, Depends(get_db)]


def optional_session(request: Request, db: Db) -> AuthSession | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    now = datetime.now(UTC)
    session = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(token)))
    if session is None or session.expires_at <= now or session.user.status != "active":
        return None
    if request.method not in _SAFE_METHODS:
        sent = request.headers.get(CSRF_HEADER, "")
        if not hmac.compare_digest(sent.encode(), session.csrf_token.encode()):
            raise AppError(
                403, "csrf_failed", "Your session expired. Reload the page and try again."
            )
    if now - session.last_seen_at > timedelta(hours=1):
        session.last_seen_at = now
        db.commit()
    return session


def current_session(
    session: Annotated[AuthSession | None, Depends(optional_session)],
) -> AuthSession:
    if session is None:
        raise AppError(401, "not_signed_in", "Sign in to continue.")
    return session


def current_user(session: Annotated[AuthSession, Depends(current_session)]) -> User:
    return session.user


def verified_user(user: Annotated[User, Depends(current_user)]) -> User:
    if user.email_verified_at is None:
        raise AppError(403, "email_not_verified", "Verify your email address first.")
    return user


CurrentSession = Annotated[AuthSession, Depends(current_session)]
OptionalSession = Annotated[AuthSession | None, Depends(optional_session)]
CurrentUser = Annotated[User, Depends(current_user)]
VerifiedUser = Annotated[User, Depends(verified_user)]


def member(user: Annotated[User, Depends(verified_user)]) -> User:
    """A verified account with a public profile: needed to post, comment, follow or react."""
    if user.profile is None:
        raise AppError(403, "profile_required", "Choose a username before you take part.")
    return user


def moderator(user: Annotated[User, Depends(member)]) -> User:
    if not user.is_moderator:
        raise AppError(403, "not_allowed", "Only moderators can do that.")
    return user


Member = Annotated[User, Depends(member)]
Moderator = Annotated[User, Depends(moderator)]


def admin(user: Annotated[User, Depends(member)]) -> User:
    """Scolia's admins: they also handle copyright notices (ARCHITECTURE.md 10.3)."""
    if user.role != "admin":
        raise AppError(403, "not_allowed", "Only admins can do that.")
    return user


Admin = Annotated[User, Depends(admin)]
