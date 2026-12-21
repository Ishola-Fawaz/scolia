"""Health checks for people, load balancers and containers."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AppError

router = APIRouter(prefix="/health", tags=["health"])


class Health(BaseModel):
    status: Literal["ok"] = "ok"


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
