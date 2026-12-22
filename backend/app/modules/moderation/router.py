import uuid

from fastapi import APIRouter, status

from app.core.rate_limit import limit
from app.modules.auth.dependencies import Db, Member, Moderator
from app.modules.auth.schemas import Message
from app.modules.moderation import service
from app.modules.moderation.schemas import ReportIn, ReportOut, ResolveIn

router = APIRouter(tags=["moderation"])


@router.post("/reports", status_code=status.HTTP_202_ACCEPTED)
def report(data: ReportIn, user: Member, db: Db) -> Message:
    limit(f"report:{user.id}", 20, 3600)
    service.report(db, user, data)
    return Message(message="Thanks for reporting this. A moderator will review it.")


@router.get("/moderation/reports")
def review_queue(_: Moderator, db: Db) -> list[ReportOut]:
    return service.queue(db)


@router.post("/moderation/reports/{report_id}/resolve", status_code=status.HTTP_204_NO_CONTENT)
def resolve(report_id: uuid.UUID, data: ResolveIn, moderator: Moderator, db: Db) -> None:
    service.resolve(db, moderator, report_id, data)
