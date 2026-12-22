"""Health checks for people, load balancers and containers."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.client_ip import client_ip
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError

router = APIRouter(prefix="/health", tags=["health"])


class Health(BaseModel):
    status: Literal["ok"] = "ok"


class ClientCheck(BaseModel):
    client_ip: str
    forwarded_for: str | None
    trusted_proxies: int


@router.get("")
def live() -> Health:
    """The process is running."""
    return Health()


@router.get("/ready")
def ready(db: Annotated[Session, Depends(get_db)]) -> Health:
    """The process can reach its database."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise AppError(503, "database_unavailable", "The database can't be reached.") from exc
    return Health()


@router.get("/client", include_in_schema=False)
def client(request: Request) -> ClientCheck:
    """Which address the API thinks you're visiting from, to check TRUSTED_PROXIES after a
    deploy. It shows only your own request's details, and is off in production."""
    if not get_settings().show_docs:
        raise AppError(404, "not_found", "Not found.")
    return ClientCheck(
        client_ip=client_ip(request),
        forwarded_for=request.headers.get("x-forwarded-for"),
        trusted_proxies=get_settings().trusted_proxies,
    )
