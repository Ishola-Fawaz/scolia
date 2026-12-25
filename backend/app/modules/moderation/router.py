import uuid

from fastapi import APIRouter, Request, status

from app.core.client_ip import client_ip
from app.core.rate_limit import limit
from app.modules.auth.dependencies import Db, Member, Moderator
from app.modules.auth.schemas import Message
from app.modules.copyright.schemas import CounterNoticeIn
from app.modules.moderation import service
from app.modules.moderation.schemas import (
    AppealDecisionIn,
    AppealIn,
    AppealQueueItem,
    DecisionOut,
    LogPage,
    RemovalIn,
    ReportIn,
    ReportOut,
    ResolveIn,
    SuspensionAppealIn,
)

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


@router.post("/communities/{slug}/removals", status_code=status.HTTP_204_NO_CONTENT)
def community_remove(slug: str, data: RemovalIn, user: Member, db: Db) -> None:
    """A community's moderator removes something posted in it."""
    limit(f"removal:{user.id}", 60, 3600)
    service.community_remove(db, user, slug, data)


# Appeals: the member a decision affects sees it and can appeal it once.


@router.get("/decisions/{action_id}")
def decision(action_id: uuid.UUID, user: Member, db: Db) -> DecisionOut:
    return service.decision(db, user, action_id)


@router.post("/decisions/{action_id}/appeal", status_code=status.HTTP_201_CREATED)
def appeal(action_id: uuid.UUID, data: AppealIn, user: Member, db: Db) -> DecisionOut:
    limit(f"appeal:{user.id}", 10, 3600)
    return service.appeal(db, user, action_id, data)


@router.post("/decisions/{action_id}/counter-notice", status_code=status.HTTP_201_CREATED)
def counter_notice(
    action_id: uuid.UUID, data: CounterNoticeIn, user: Member, db: Db
) -> DecisionOut:
    limit(f"counter-notice:{user.id}", 10, 3600)
    return service.counter_notice(db, user, action_id, data)


@router.post("/appeals/suspension", status_code=status.HTTP_202_ACCEPTED)
def appeal_suspension(data: SuspensionAppealIn, request: Request, db: Db) -> Message:
    limit(f"suspension-appeal:{client_ip(request)}", 10, 3600)
    limit(f"suspension-appeal:{data.email}", 5, 3600)
    service.appeal_suspension(db, data)
    return Message(message="Thanks. A moderator will review your appeal.")


@router.get("/moderation/appeals")
def appeals(moderator: Moderator, db: Db) -> list[AppealQueueItem]:
    return service.appeals(db, moderator)


@router.post("/moderation/appeals/{appeal_id}/decide", status_code=status.HTTP_204_NO_CONTENT)
def decide(appeal_id: uuid.UUID, data: AppealDecisionIn, moderator: Moderator, db: Db) -> None:
    service.decide(db, moderator, appeal_id, data)


@router.get("/moderation/log")
def log(_: Moderator, db: Db, cursor: str | None = None, action: str | None = None) -> LogPage:
    return service.log(db, cursor, action)
