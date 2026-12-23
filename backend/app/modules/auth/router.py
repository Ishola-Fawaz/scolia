from typing import Annotated

from fastapi import APIRouter, Request, Response, status
from fastapi.params import Cookie

from app.core.client_ip import client_ip
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.rate_limit import limit
from app.modules.auth import service
from app.modules.auth.dependencies import SESSION_COOKIE, CurrentSession, Db
from app.modules.auth.schemas import (
    AccountOut,
    EmailIn,
    LoginIn,
    Message,
    RegisterIn,
    ResetIn,
    SessionOut,
    TokenIn,
)
from app.modules.profiles.schemas import ProfileOut
from app.modules.users.models import AuthSession

router = APIRouter(prefix="/auth", tags=["auth"])
OldCookie = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]

CHECK_EMAIL = Message(
    message="Check your email. If the address can be used, we've sent a link to continue."
)
HOUR = 3600


def _ip(request: Request) -> str:
    return client_ip(request)


def session_out(session: AuthSession, *, reopened: bool = False) -> SessionOut:
    user = session.user
    return SessionOut(
        user=AccountOut(
            id=user.id,
            email=user.email,
            email_verified=user.email_verified_at is not None,
            role=user.role,
        ),
        profile=ProfileOut.from_model(user.profile) if user.profile else None,
        csrf_token=session.csrf_token,
        reopened=reopened,
    )


def _set_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_days * 24 * HOUR,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
    )


@router.post("/register", status_code=status.HTTP_202_ACCEPTED)
def register(data: RegisterIn, request: Request, db: Db) -> Message:
    limit(f"register:{_ip(request)}", 10, HOUR)
    limit(f"email:{data.email}", 5, HOUR)
    service.register(db, data)
    return CHECK_EMAIL


@router.post("/resend-verification", status_code=status.HTTP_202_ACCEPTED)
def resend_verification(data: EmailIn, request: Request, db: Db) -> Message:
    limit(f"resend:{_ip(request)}", 10, HOUR)
    limit(f"email:{data.email}", 5, HOUR)
    service.resend_verification(db, data.email)
    return CHECK_EMAIL


@router.post("/verify-email")
def verify_email(
    data: TokenIn, request: Request, response: Response, db: Db, old: OldCookie = None
) -> SessionOut:
    limit(f"token:{_ip(request)}", 30, HOUR)
    user = service.verify_email(db, data.token)
    token, session = service.start_session(db, user, old)
    _set_cookie(response, token)
    return session_out(session)


@router.post("/login", response_model=SessionOut)
def login(
    data: LoginIn,
    request: Request,
    response: Response,
    db: Db,
    old: OldCookie = None,
):
    limit(f"login:{_ip(request)}", 30, 15 * 60)
    limit(f"login:{data.email}", 10, 15 * 60)
    user, reopened = service.authenticate(db, data.email, data.password)
    if user.email_verified_at is None:
        service.send_verification(db, user)  # queued and committed, so it survives the error
        raise AppError(
            403,
            "email_not_verified",
            "Confirm your email address first. We've sent you a new link.",
        )
    token, session = service.start_session(db, user, old)
    _set_cookie(response, token)
    return session_out(session, reopened=reopened)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(session: CurrentSession, response: Response, db: Db) -> None:
    service.end_session(db, session)
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.get("/session")
def get_session(session: CurrentSession) -> SessionOut:
    return session_out(session)


@router.post("/password-reset", status_code=status.HTTP_202_ACCEPTED)
def request_password_reset(data: EmailIn, request: Request, db: Db) -> Message:
    limit(f"reset:{_ip(request)}", 10, HOUR)
    limit(f"email:{data.email}", 5, HOUR)
    service.request_password_reset(db, data.email)
    return CHECK_EMAIL


@router.post("/password-reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(data: ResetIn, request: Request, response: Response, db: Db) -> None:
    limit(f"token:{_ip(request)}", 30, HOUR)
    service.reset_password(db, data.token, data.password)
    response.delete_cookie(SESSION_COOKIE, path="/")
