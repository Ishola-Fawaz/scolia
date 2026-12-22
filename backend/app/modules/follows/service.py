import uuid

from sqlalchemy import Select, delete, exists, or_, select, union
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.follows.models import Block, Follow
from app.modules.notifications.service import forget_between, notify
from app.modules.users.models import User


def hidden_ids(viewer_id: uuid.UUID | None) -> Select:
    """People the viewer blocked or was blocked by. Their content is hidden from the viewer."""
    if viewer_id is None:
        return select(Block.blocked_id).where(False)
    return (
        union(
            select(Block.blocked_id).where(Block.blocker_id == viewer_id),
            select(Block.blocker_id).where(Block.blocked_id == viewer_id),
        )
        .subquery()
        .select()
    )


def blocked_either_way(db: Session, a: uuid.UUID, b: uuid.UUID) -> bool:
    return db.scalar(
        select(
            exists().where(
                or_(
                    (Block.blocker_id == a) & (Block.blocked_id == b),
                    (Block.blocker_id == b) & (Block.blocked_id == a),
                )
            )
        )
    )


def follow(db: Session, user: User, target: User) -> None:
    if target.id == user.id:
        raise AppError(422, "cannot_follow_self", "You can't follow yourself.")
    if blocked_either_way(db, user.id, target.id):
        raise AppError(403, "not_allowed", "You can't follow this account.")
    added = db.execute(
        insert(Follow).values(follower_id=user.id, followee_id=target.id).on_conflict_do_nothing()
    ).rowcount
    if added:
        notify(db, recipient_id=target.id, actor_id=user.id, kind="follow")
    db.commit()


def unfollow(db: Session, user: User, target: User) -> None:
    db.execute(delete(Follow).where(Follow.follower_id == user.id, Follow.followee_id == target.id))
    db.commit()


def block(db: Session, user: User, target: User) -> None:
    if target.id == user.id:
        raise AppError(422, "cannot_block_self", "You can't block yourself.")
    db.execute(
        insert(Block).values(blocker_id=user.id, blocked_id=target.id).on_conflict_do_nothing()
    )
    # Blocking ends any follow in either direction.
    db.execute(
        delete(Follow).where(
            or_(
                (Follow.follower_id == user.id) & (Follow.followee_id == target.id),
                (Follow.follower_id == target.id) & (Follow.followee_id == user.id),
            )
        )
    )
    forget_between(db, user.id, target.id)
    db.commit()


def unblock(db: Session, user: User, target: User) -> None:
    db.execute(delete(Block).where(Block.blocker_id == user.id, Block.blocked_id == target.id))
    db.commit()


def is_following(db: Session, follower: uuid.UUID, followee: uuid.UUID) -> bool:
    return db.scalar(
        select(exists().where(Follow.follower_id == follower, Follow.followee_id == followee))
    )


def has_blocked(db: Session, blocker: uuid.UUID, blocked: uuid.UUID) -> bool:
    return db.scalar(
        select(exists().where(Block.blocker_id == blocker, Block.blocked_id == blocked))
    )
