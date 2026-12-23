"""Notifications, recorded in the same transaction as the action that caused them.

Nobody is told about their own actions, about anything from someone they've blocked or
who has blocked them, or about content that has since been deleted or removed.
"""

import html
import re
import uuid
from datetime import datetime, timedelta

import nh3
from sqlalchemy import Select, and_, delete, exists, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, aliased

from app.core import pagination
from app.modules.follows.models import Block
from app.modules.moderation.models import ModerationAction
from app.modules.notifications.models import Notification, NotificationPreference
from app.modules.notifications.schemas import NotificationOut, NotificationPage, Preferences
from app.modules.posts.models import Comment, Post
from app.modules.posts.schemas import AuthorOut
from app.modules.profiles.models import Profile
from app.modules.questions.models import Answer, Question
from app.modules.users.models import DELETED_ACCOUNT_ID, User

PAGE_SIZE = 20
EXCERPT_LENGTH = 140
FOLLOW_AGAIN_AFTER = timedelta(days=7)  # unfollowing and following back isn't news
_PREFERENCE = {
    "post_reply": "replies",
    "comment_reply": "replies",
    "answer": "answers",
    "answer_accepted": "accepted",
    "follow": "follows",
}
_BLOCK_END = re.compile(r"<(?:br|/p|/li|/h\d|/blockquote|/pre)\b[^>]*>")


def _blocked_either_way(a, b):
    return exists().where(
        or_(
            and_(Block.blocker_id == a, Block.blocked_id == b),
            and_(Block.blocker_id == b, Block.blocked_id == a),
        )
    )


def notify(
    db: Session,
    *,
    recipient_id: uuid.UUID,
    actor_id: uuid.UUID,
    kind: str,
    post_id: uuid.UUID | None = None,
    comment_id: uuid.UUID | None = None,
    question_id: uuid.UUID | None = None,
    answer_id: uuid.UUID | None = None,
) -> None:
    """Add a notification to the caller's transaction, unless the recipient wouldn't want it."""
    if recipient_id in (actor_id, DELETED_ACCOUNT_ID):
        return
    if db.scalar(select(_blocked_either_way(recipient_id, actor_id))):
        return
    preferences = db.get(NotificationPreference, recipient_id)
    if preferences is not None and not getattr(preferences, _PREFERENCE[kind]):
        return
    if kind == "follow":
        recent = exists().where(
            Notification.recipient_id == recipient_id,
            Notification.actor_id == actor_id,
            Notification.kind == "follow",
            Notification.created_at > func.now() - FOLLOW_AGAIN_AFTER,
        )
        if db.scalar(select(recent)):
            return
    if kind == "answer_accepted":  # accepted, unaccepted and accepted again: tell them once
        told = exists().where(Notification.kind == kind, Notification.answer_id == answer_id)
        if db.scalar(select(told)):
            return
    db.add(
        Notification(
            recipient_id=recipient_id,
            actor_id=actor_id,
            kind=kind,
            post_id=post_id,
            comment_id=comment_id,
            question_id=question_id,
            answer_id=answer_id,
        )
    )


def notify_moderation(
    db: Session, *, recipient_id: uuid.UUID, kind: str, action_id: uuid.UUID
) -> None:
    """A moderation notice, in the caller's transaction: always sent, and from no one by name."""
    if recipient_id != DELETED_ACCOUNT_ID:
        db.add(Notification(recipient_id=recipient_id, kind=kind, action_id=action_id))


def forget_between(db: Session, a: uuid.UUID, b: uuid.UUID) -> None:
    """Delete notifications between two people, as when one blocks the other."""
    db.execute(
        delete(Notification)
        .where(
            or_(
                and_(Notification.recipient_id == a, Notification.actor_id == b),
                and_(Notification.recipient_id == b, Notification.actor_id == a),
            )
        )
        .execution_options(synchronize_session=False)
    )


def _visible(user: User) -> Select:
    actor = aliased(User)
    return (
        select(
            Notification,
            Profile.username,
            Profile.display_name,
            Comment.body_html,
            Question.title,
            ModerationAction.target_type,
        )
        # Moderation notices have no actor.
        .outerjoin(actor, actor.id == Notification.actor_id)
        .outerjoin(Profile, Profile.user_id == Notification.actor_id)
        .outerjoin(ModerationAction, ModerationAction.id == Notification.action_id)
        .outerjoin(Post, Post.id == Notification.post_id)
        .outerjoin(Comment, Comment.id == Notification.comment_id)
        .outerjoin(Question, Question.id == Notification.question_id)
        .outerjoin(Answer, Answer.id == Notification.answer_id)
        .where(
            Notification.recipient_id == user.id,
            or_(Notification.actor_id.is_(None), actor.status == "active"),
            ~_blocked_either_way(user.id, Notification.actor_id),
            or_(Notification.post_id.is_(None), Post.status == "published"),
            # A reply on someone's post can't reach a person that post's author has blocked.
            or_(Notification.post_id.is_(None), ~_blocked_either_way(user.id, Post.author_id)),
            or_(Notification.comment_id.is_(None), Comment.status == "published"),
            or_(Notification.question_id.is_(None), Question.status == "published"),
            or_(Notification.answer_id.is_(None), Answer.status == "published"),
        )
    )


def _excerpt(body_html: str | None) -> str | None:
    if not body_html:
        return None
    text = html.unescape(nh3.clean(_BLOCK_END.sub(" ", body_html), tags=set()))
    text = " ".join(text.split())
    if len(text) <= EXCERPT_LENGTH:
        return text
    return text[: EXCERPT_LENGTH - 1].rstrip() + "…"


def _out(
    found: Notification,
    username: str | None,
    display_name: str | None,
    reply_html: str | None,
    question_title: str | None,
    target_type: str | None,
) -> NotificationOut:
    replying = found.kind in ("post_reply", "comment_reply")
    return NotificationOut(
        id=found.id,
        kind=found.kind,
        created_at=found.created_at,
        read=found.read_at is not None,
        actor=AuthorOut(username=username, display_name=display_name) if username else None,
        post_id=found.post_id,
        comment_id=found.comment_id,
        question_id=found.question_id,
        answer_id=found.answer_id,
        excerpt=_excerpt(reply_html) if replying else question_title,
        action_id=found.action_id,
        target_type=target_type,
    )


def page(db: Session, user: User, cursor: str | None) -> NotificationPage:
    """Newest first, continuing after the cursor's notification."""
    query = _visible(user)
    if cursor:
        when, last_id = pagination.decode(cursor)
        query = query.where(
            or_(
                Notification.created_at < when,
                and_(Notification.created_at == when, Notification.id < last_id),
            )
        )
    rows = db.execute(
        query.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(PAGE_SIZE + 1)
    ).all()
    more = len(rows) > PAGE_SIZE
    rows = rows[:PAGE_SIZE]
    last = rows[-1][0] if rows else None
    return NotificationPage(
        items=[_out(*row) for row in rows],
        next_cursor=pagination.encode(last.created_at, last.id) if more and last else None,
    )


def has_new(db: Session, user: User) -> bool:
    return bool(db.scalar(select(_visible(user).where(Notification.read_at.is_(None)).exists())))


def mark_read(db: Session, user: User, up_to: datetime) -> None:
    """Mark everything up to the newest notification the person has seen as read.

    Anything that arrived after they loaded the list stays new.
    """
    db.execute(
        update(Notification)
        .where(
            Notification.recipient_id == user.id,
            Notification.read_at.is_(None),
            Notification.created_at <= up_to,
        )
        .values(read_at=func.now())
        .execution_options(synchronize_session=False)
    )
    db.commit()


def get_preferences(db: Session, user: User) -> Preferences:
    found = db.get(NotificationPreference, user.id)
    if found is None:
        return Preferences()
    return Preferences(
        replies=found.replies, answers=found.answers, accepted=found.accepted, follows=found.follows
    )


def set_preferences(db: Session, user: User, data: Preferences) -> Preferences:
    values = data.model_dump()
    db.execute(
        insert(NotificationPreference)
        .values(user_id=user.id, **values)
        .on_conflict_do_update(
            index_elements=["user_id"], set_={**values, "updated_at": func.now()}
        )
    )
    db.commit()
    return data
