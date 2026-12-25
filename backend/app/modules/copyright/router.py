import uuid

from fastapi import APIRouter, Request, status

from app.core.client_ip import client_ip
from app.core.rate_limit import limit
from app.modules.auth.dependencies import Admin, Db
from app.modules.copyright import service
from app.modules.copyright.schemas import HandleIn, NoticeAdminOut, NoticeIn, NoticeReceipt

router = APIRouter(tags=["copyright"])
HOUR = 3600


@router.post("/copyright-notices", status_code=status.HTTP_201_CREATED)
def send_notice(data: NoticeIn, request: Request, db: Db) -> NoticeReceipt:
    """Public: rights holders don't need an account."""
    limit(f"copyright:{client_ip(request)}", 10, HOUR)
    limit(f"copyright-email:{data.claimant_email.lower()}", 20, 24 * HOUR)
    return NoticeReceipt(reference=service.submit(db, data))


@router.get("/copyright/notices")
def list_notices(user: Admin, db: Db) -> list[NoticeAdminOut]:
    return service.notices(db)


@router.post("/copyright/notices/{notice_id}/takedown", status_code=status.HTTP_204_NO_CONTENT)
def take_down(notice_id: uuid.UUID, data: HandleIn, user: Admin, db: Db) -> None:
    service.takedown(db, user, notice_id, data.note)


@router.post("/copyright/notices/{notice_id}/reject", status_code=status.HTTP_204_NO_CONTENT)
def reject(notice_id: uuid.UUID, data: HandleIn, user: Admin, db: Db) -> None:
    service.reject(db, user, notice_id, data.note)


@router.post("/copyright/notices/{notice_id}/restore", status_code=status.HTTP_204_NO_CONTENT)
def restore(notice_id: uuid.UUID, data: HandleIn, user: Admin, db: Db) -> None:
    service.restore(db, user, notice_id, data.note)
