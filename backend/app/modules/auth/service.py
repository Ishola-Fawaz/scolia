"""Registration, sign-in and recovery. Responses never reveal whether an email has an account."""

from datetime import UTC, datetime, timedelta

from fastapi import BackgroundTasks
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
from app.modules.auth.schemas import RegisterIn
from app.modules.users.models import AccountToken, AuthSession, PolicyAcceptance, User

VERIFY_EMAIL = "verify_email"
RESET_PASSWORD = "reset_password"  # noqa: S105 (a token purpose, not a password)
_LIFETIME = {VERIFY_EMAIL: timedelta(hours=24), RESET_PASSWORD: timedelta(hours=1)}
INVALID_LINK = AppError(
    400, "invalid_link", "This link has expired or was already used. Request a new one."
)


def _now() -> datetime:
    return datetime.now(UTC)


def _find_user(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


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


def _send_verification(db: Session, user: User, background: BackgroundTasks) -> None:
    link = _link("/verify-email", _issue_token(db, user, VERIFY_EMAIL))
    background.add_task(
        send_email,
        user.email,
        "Confirm your email for Scolia",
        f"Open this link to confirm your email address:\n\n{link}\n\n"
        "It works for 24 hours. If you didn't sign up for Scolia, ignore this email.",
    )


def register(db: Session, data: RegisterIn, background: BackgroundTasks) -> None:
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
            _send_verification(db, user, background)
            db.commit()
            return
    if existing is None:
        return
    if existing.email_verified_at is None:
        _send_verification(db, existing, background)
        db.commit()
    else:
        background.add_task(
            send_email,
            existing.email,
            "Someone tried to sign up with your email",
            "Someone tried to create a Scolia account with this email address, "
            "but you already have one. You can sign in, or reset your password here:\n\n"
            f"{get_settings().frontend_url}/forgot-password\n\n"
            "If this wasn't you, you can ignore this email.",
        )


def resend_verification(db: Session, email: str, background: BackgroundTasks) -> None:
    user = _find_user(db, email)
    if user is not None and user.email_verified_at is None and user.status == "active":
        _send_verification(db, user, background)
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
    if user is None or user.status != "active":
        raise INVALID_LINK
    return user


def verify_email(db: Session, token: str) -> User:
    user = _use_token(db, token, VERIFY_EMAIL)
    user.email_verified_at = user.email_verified_at or _now()
    db.commit()
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    """Check the password. The caller handles accounts whose email isn't verified yet."""
    user = _find_user(db, email)
    if not verify_password(user.password_hash if user else None, password) or user is None:
        raise AppError(401, "invalid_credentials", "That email and password don't match.")
    if user.status != "active":
        raise AppError(403, "account_suspended", "This account is suspended. Contact support.")
    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    db.commit()
    return user


def send_verification(db: Session, user: User, background: BackgroundTasks) -> None:
    _send_verification(db, user, background)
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


def request_password_reset(db: Session, email: str, background: BackgroundTasks) -> None:
    user = _find_user(db, email)
    if user is None or user.status != "active":
        return
    link = _link("/reset-password", _issue_token(db, user, RESET_PASSWORD))
    db.commit()
    background.add_task(
        send_email,
        user.email,
        "Reset your Scolia password",
        f"Open this link to choose a new password:\n\n{link}\n\n"
        "It works for 1 hour. If you didn't ask for this, ignore this email; "
        "your password hasn't changed.",
    )


def reset_password(db: Session, token: str, password: str) -> None:
    user = _use_token(db, token, RESET_PASSWORD)
    user.password_hash = hash_password(password)
    user.email_verified_at = user.email_verified_at or _now()  # The link proved they own it.
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))  # Sign out everywhere.
    db.commit()
