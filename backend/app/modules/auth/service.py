"""Registration, sign-in and recovery. Responses never reveal whether an email has an account."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import (
    hash_password,
    hash_token,
    new_token,
    password_needs_rehash,
    verify_password,
)
from app.integrations.email import send_email
from app.jobs.queue import Retry, enqueue, task
from app.modules.auth.schemas import RegisterIn
from app.modules.users.models import (
    DELETED_ACCOUNT_ID,
    AccountToken,
    AuthSession,
    PolicyAcceptance,
    User,
)

VERIFY_EMAIL = "verify_email"
RESET_PASSWORD = "reset_password"  # noqa: S105 (a token purpose, not a password)
_LIFETIME = {VERIFY_EMAIL: timedelta(hours=24), RESET_PASSWORD: timedelta(hours=1)}
INVALID_LINK = AppError(
    400, "invalid_link", "This link has expired or was already used. Request a new one."
)


def _now() -> datetime:
    return datetime.now(UTC)


def _find_user(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email, User.id != DELETED_ACCOUNT_ID))


def _issue_token(db: Session, user: User, purpose: str) -> str:
    # A new link replaces any unused one for the same purpose.
    db.execute(
        update(AccountToken)
        .where(
            AccountToken.user_id == user.id,
            AccountToken.purpose == purpose,
            AccountToken.used_at.is_(None),
        )
        .values(used_at=_now())
    )
    token = new_token()
    db.add(
        AccountToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=hash_token(token),
            expires_at=_now() + _LIFETIME[purpose],
        )
    )
    return token


def _link(path: str, token: str) -> str:
    return f"{get_settings().frontend_url}{path}?token={token}"


def _send_verification(db: Session, user: User) -> None:
    enqueue(db, "auth.verify_email", user_id=str(user.id))


def register(db: Session, data: RegisterIn) -> None:
    password_hash = hash_password(
        data.password
    )  # Always hashed, so timing doesn't reveal accounts.
    existing = _find_user(db, data.email)
    if existing is None:
        settings = get_settings()
        user = User(email=data.email, password_hash=password_hash, age_confirmed_at=_now())
        db.add(user)
        try:
            db.flush()
        except IntegrityError:  # Registered at the same moment by another request.
            db.rollback()
            existing = _find_user(db, data.email)
        else:
            db.add_all(
                [
                    PolicyAcceptance(
                        user_id=user.id, policy="terms", version=settings.terms_version
                    ),
                    PolicyAcceptance(
                        user_id=user.id, policy="privacy", version=settings.privacy_version
                    ),
                ]
            )
            _send_verification(db, user)
            db.commit()
            return
    if existing is None:
        return
    if existing.email_verified_at is None:
        _send_verification(db, existing)
    else:
        enqueue(db, "auth.already_registered", user_id=str(existing.id))
    db.commit()


def resend_verification(db: Session, email: str) -> None:
    user = _find_user(db, email)
    if user is not None and user.email_verified_at is None and user.status == "active":
        _send_verification(db, user)
        db.commit()


def _use_token(db: Session, token: str, purpose: str) -> User:
    record = db.scalar(
        select(AccountToken)
        .where(AccountToken.token_hash == hash_token(token), AccountToken.purpose == purpose)
        .with_for_update()
    )
    if record is None or record.used_at is not None or record.expires_at <= _now():
        raise INVALID_LINK
    record.used_at = _now()
    user = db.get(User, record.user_id)
    # A closed account can still reset its password, to sign in and keep the account.
    allowed = ("active", "closed") if purpose == RESET_PASSWORD else ("active",)
    if user is None or user.status not in allowed:
        raise INVALID_LINK
    return user


def verify_email(db: Session, token: str) -> User:
    user = _use_token(db, token, VERIFY_EMAIL)
    user.email_verified_at = user.email_verified_at or _now()
    db.commit()
    return user


def authenticate(db: Session, email: str, password: str) -> tuple[User, bool]:
    """Check the password, and say whether signing in reopened a closed account.

    The caller handles accounts whose email isn't verified yet.
    """
    user = _find_user(db, email)
    if not verify_password(user.password_hash if user else None, password) or user is None:
        raise AppError(401, "invalid_credentials", "That email and password don't match.")
    reopened = user.status == "closed"
    if reopened:  # Signing in within 30 days cancels the deletion (accounts/service.py).
        user.status, user.deletion_requested_at = "active", None
    if user.status != "active":
        raise AppError(
            403,
            "account_suspended",
            "This account is suspended. You can appeal if you think it's a mistake.",
        )
    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    db.commit()
    return user, reopened


def send_verification(db: Session, user: User) -> None:
    _send_verification(db, user)
    db.commit()


def start_session(db: Session, user: User, previous: str | None) -> tuple[str, AuthSession]:
    """A fresh session ID on every sign-in, so an old or planted ID can't be reused."""
    if previous:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == hash_token(previous)))
    token = new_token()
    session = AuthSession(
        user_id=user.id,
        token_hash=hash_token(token),
        csrf_token=new_token(),
        expires_at=_now() + timedelta(days=get_settings().session_days),
    )
    db.add(session)
    db.commit()
    return token, session


def end_session(db: Session, session: AuthSession) -> None:
    db.delete(session)
    db.commit()


def request_password_reset(db: Session, email: str) -> None:
    user = _find_user(db, email)
    if user is None or user.status not in ("active", "closed"):
        return
    enqueue(db, "auth.reset_password", user_id=str(user.id))
    db.commit()


def reset_password(db: Session, token: str, password: str) -> None:
    user = _use_token(db, token, RESET_PASSWORD)
    user.password_hash = hash_password(password)
    user.email_verified_at = user.email_verified_at or _now()  # The link proved they own it.
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))  # Sign out everywhere.
    db.commit()


# Emails, sent by the job queue. Each link is created when its email is sent, so no
# working link ever waits in the queue, and a retry sends a fresh one.


def _deliver(to: str, subject: str, body: str) -> None:
    if not send_email(to, subject, body):
        raise Retry("email not sent")


def _active_user(db: Session, user_id: str) -> User | None:
    user = db.get(User, uuid.UUID(user_id))
    return user if user is not None and user.status == "active" else None


@task("auth.verify_email")
def deliver_verification(db: Session, user_id: str) -> None:
    user = _active_user(db, user_id)
    if user is None or user.email_verified_at is not None:
        return  # gone, or confirmed already
    link = _link("/verify-email", _issue_token(db, user, VERIFY_EMAIL))
    db.commit()  # The link must work before the email arrives.
    _deliver(
        user.email,
        "Confirm your email for Scolia",
        f"Open this link to confirm your email address:\n\n{link}\n\n"
        "It works for 24 hours. If you didn't sign up for Scolia, ignore this email.",
    )


@task("auth.already_registered")
def deliver_already_registered(db: Session, user_id: str) -> None:
    user = _active_user(db, user_id)
    if user is None:
        return
    _deliver(
        user.email,
        "Someone tried to sign up with your email",
        "Someone tried to create a Scolia account with this email address, "
        "but you already have one. You can sign in, or reset your password here:\n\n"
        f"{get_settings().frontend_url}/forgot-password\n\n"
        "If this wasn't you, you can ignore this email.",
    )


@task("auth.reset_password")
def deliver_password_reset(db: Session, user_id: str) -> None:
    user = db.get(User, uuid.UUID(user_id))
    if user is None or user.status not in ("active", "closed"):
        return
    link = _link("/reset-password", _issue_token(db, user, RESET_PASSWORD))
    db.commit()
    _deliver(
        user.email,
        "Reset your Scolia password",
        f"Open this link to choose a new password:\n\n{link}\n\n"
        "It works for 1 hour. If you didn't ask for this, ignore this email; "
        "your password hasn't changed.",
    )


@task("auth.account_closed")
def deliver_account_closed(db: Session, user_id: str) -> None:
    user = db.get(User, uuid.UUID(user_id))
    if user is None or user.status != "closed" or user.deletion_requested_at is None:
        return  # erased already, or reopened
    erase_on = user.deletion_requested_at + timedelta(days=30)
    day = f"{erase_on.day} {erase_on:%B %Y}"
    _deliver(
        user.email,
        "Your Scolia account will be deleted",
        f"You deleted your Scolia account. It's hidden now, and on {day} it and everything "
        "about you will be erased for good. Questions and answers you wrote will stay, "
        'shown as "Deleted account".\n\n'
        f"Changed your mind, or wasn't this you? Sign in before then to keep your account:\n\n"
        f"{get_settings().frontend_url.rstrip('/')}/sign-in\n",
    )
