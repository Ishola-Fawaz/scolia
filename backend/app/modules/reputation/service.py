"""Reputation rules (docs/ARCHITECTURE.md 8.5).

Every change is an event; the total in user_reputation always equals the sum of a
user's events. Undoing an action deletes the events it created and subtracts them.
"""

import uuid

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.reputation.models import ReputationEvent, UserReputation
from app.modules.users.models import DELETED_ACCOUNT_ID

POINTS = {
    "answer_accepted": 15,
    "answer_upvoted": 5,
    "question_upvoted": 2,
    "answer_downvoted": -1,
    "question_downvoted": -1,
}


def _bump(db: Session, user_id: uuid.UUID, change: int) -> None:
    if change:
        db.execute(
            insert(UserReputation)
            .values(user_id=user_id, total=change)
            .on_conflict_do_update(
                index_elements=[UserReputation.user_id],
                set_={"total": UserReputation.total + change},
            )
        )


def award(
    db: Session,
    user_id: uuid.UUID,
    kind: str,
    source_type: str,
    source_id: uuid.UUID,
    actor_id: uuid.UUID | None,
) -> None:
    if user_id == DELETED_ACCOUNT_ID:
        return  # an erased account's questions and answers earn nothing
    points = POINTS[kind]
    db.add(
        ReputationEvent(
            user_id=user_id,
            kind=kind,
            points=points,
            source_type=source_type,
            source_id=source_id,
            actor_id=actor_id,
        )
    )
    _bump(db, user_id, points)


def revoke(
    db: Session,
    source_type: str,
    source_id: uuid.UUID,
    *,
    kinds: tuple[str, ...] | None = None,
    actor_id: uuid.UUID | None = None,
) -> None:
    """Delete the matching events and take their points back."""
    query = delete(ReputationEvent).where(
        ReputationEvent.source_type == source_type, ReputationEvent.source_id == source_id
    )
    if kinds is not None:
        query = query.where(ReputationEvent.kind.in_(kinds))
    if actor_id is not None:
        query = query.where(ReputationEvent.actor_id == actor_id)
    for user_id, points in db.execute(
        query.returning(ReputationEvent.user_id, ReputationEvent.points)
    ).all():
        _bump(db, user_id, -points)


def total(db: Session, user_id: uuid.UUID) -> int:
    return db.scalar(select(UserReputation.total).where(UserReputation.user_id == user_id)) or 0
