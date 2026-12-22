from datetime import datetime

from fastapi import APIRouter, status
from pydantic import BaseModel

from app.modules.auth.dependencies import Db, Member
from app.modules.notifications import service
from app.modules.notifications.schemas import NotificationPage, NotificationStatus, Preferences

router = APIRouter(prefix="/notifications", tags=["notifications"])


class ReadIn(BaseModel):
    up_to: datetime  # the newest notification the person was shown


@router.get("")
def list_notifications(user: Member, db: Db, cursor: str | None = None) -> NotificationPage:
    return service.page(db, user, cursor)


@router.get("/status")
def notification_status(user: Member, db: Db) -> NotificationStatus:
    """Polled by the app about once a minute to show or hide the dot."""
    return NotificationStatus(new=service.has_new(db, user))


@router.post("/read", status_code=status.HTTP_204_NO_CONTENT)
def mark_read(data: ReadIn, user: Member, db: Db) -> None:
    service.mark_read(db, user, data.up_to)


@router.get("/preferences")
def get_preferences(user: Member, db: Db) -> Preferences:
    return service.get_preferences(db, user)


@router.put("/preferences")
def set_preferences(data: Preferences, user: Member, db: Db) -> Preferences:
    return service.set_preferences(db, user, data)
