"""Closing, reopening, erasing and exporting accounts (docs/ARCHITECTURE.md 10.1).

Deleting an account closes it at once: its owner is signed out everywhere and everything they
wrote is hidden. Thirty days later it's erased, unless they sign in again, which reopens it.
Erasing keeps the questions and answers they wrote, under "Deleted account", so threads other
people rely on stay whole. Their posts and comments become placeholders, as when they delete
one, so replies from others stay in place. Everything else about them goes.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import case, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import verify_password
from app.jobs.queue import enqueue
from app.modules.bookmarks.models import Bookmark
from app.modules.communities.models import Community, CommunityMember
from app.modules.files.models import File
from app.modules.follows.models import Block, Follow
from app.modules.moderation.models import Appeal, Report
from app.modules.notifications.models import Notification, NotificationPreference
from app.modules.posts.models import Comment, Post
from app.modules.profiles.models import Profile
from app.modules.questions.models import Answer, AnswerVote, Question, QuestionVote
from app.modules.questions.service import withdraw_votes
from app.modules.reactions.models import Reaction
from app.modules.reputation.models import ReputationEvent, UserReputation
from app.modules.resources.models import Resource
from app.modules.users.models import DELETED_ACCOUNT_ID, AuthSession, PolicyAcceptance, User

ERASE_AFTER = timedelta(days=30)


def _now() -> datetime:
    return datetime.now(UTC)


def erase_on(user: User) -> datetime | None:
    if user.deletion_requested_at is None:
        return None
    return user.deletion_requested_at + ERASE_AFTER


def close(db: Session, user: User, password: str) -> datetime:
    """The owner deleted the account: hide it and sign them out, then erase it in 30 days."""
    if not verify_password(user.password_hash, password):
        raise AppError(403, "wrong_password", "That password isn't right.")
    user.status = "closed"
    user.deletion_requested_at = _now()
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    enqueue(db, "auth.account_closed", user_id=str(user.id))
    db.commit()
    return erase_on(user)


def _ensure_deleted_account(db: Session) -> None:
    db.execute(
        insert(User)
        .values(
            id=DELETED_ACCOUNT_ID,
            email="deleted-account@scolia.invalid",
            password_hash="!",  # noqa: S106  (not a hash, so no password matches it)
            status="active",  # so the questions and answers it holds stay visible
            role="member",
            email_verified_at=func.now(),
            age_confirmed_at=func.now(),
        )
        .on_conflict_do_nothing()
    )
    db.execute(
        insert(Profile)
        .values(
            user_id=DELETED_ACCOUNT_ID,
            # A hyphen, which no one can choose (profiles/schemas.py).
            username="deleted-account",
            display_name="Deleted account",
        )
        .on_conflict_do_nothing()
    )


def erase(db: Session, user: User) -> None:
    """Erase an account for good. The caller commits."""
    if user.id == DELETED_ACCOUNT_ID:
        return
    _ensure_deleted_account(db)
    uid = user.id
    # Undo what their votes, reactions and memberships counted. The rows themselves go with
    # the account.
    withdraw_votes(db, user)
    db.execute(
        update(Post)
        .where(Post.id.in_(select(Reaction.post_id).where(Reaction.user_id == uid)))
        .values(insightful_count=Post.insightful_count - 1)
        .execution_options(synchronize_session=False)
    )
    db.execute(
        update(Community)
        .where(
            Community.id.in_(
                select(CommunityMember.community_id).where(CommunityMember.user_id == uid)
            )
        )
        .values(member_count=Community.member_count - 1)
        .execution_options(synchronize_session=False)
    )
    # Reports about the account, its posts or its comments have nothing left to decide.
    posts = list(db.scalars(select(Post.id).where(Post.author_id == uid)))
    comments = list(db.scalars(select(Comment.id).where(Comment.author_id == uid)))
    shared = list(db.scalars(select(Resource.id).where(Resource.author_id == uid)))
    for target_type, ids in (
        ("user", [uid]),
        ("post", posts),
        ("comment", comments),
        ("resource", shared),
    ):
        if ids:
            db.execute(
                update(Report)
                .where(
                    Report.target_type == target_type,
                    Report.target_id.in_(ids),
                    Report.status == "open",
                )
                .values(status="dismissed", resolved_at=_now())
            )
    # Their posts and comments become placeholders, as when they delete one themselves.
    for post_id, published in db.execute(
        select(Comment.post_id, func.count())
        .where(Comment.author_id == uid, Comment.status == "published")
        .group_by(Comment.post_id)
    ).all():
        db.execute(
            update(Post)
            .where(Post.id == post_id)
            .values(comment_count=Post.comment_count - published)
            .execution_options(synchronize_session=False)
        )
    for model in (Post, Comment):
        db.execute(
            update(model)
            .where(model.author_id == uid)
            .values(
                status=case((model.status == "removed", "removed"), else_="deleted"),
                body="",
                body_html="",
                author_id=DELETED_ACCOUNT_ID,
            )
            .execution_options(synchronize_session=False)
        )
    # Their questions and answers stay as they are, under "Deleted account".
    for model in (Question, Answer):
        db.execute(
            update(model)
            .where(model.author_id == uid)
            .values(author_id=DELETED_ACCOUNT_ID)
            .execution_options(synchronize_session=False)
        )
    # Their uploads are erased: rows go with the account, files from storage in the background.
    for key in db.scalars(select(File.storage_key).where(File.owner_id == uid)):
        enqueue(db, "files.delete", key=key)
    # An appeal's outcome stays on record with the decision; their words don't.
    db.execute(update(Appeal).where(Appeal.appellant_id == uid).values(reason=""))
    db.flush()
    # Everything else (profile, sessions, follows, blocks, bookmarks, reactions, votes,
    # memberships, reports they made, notifications, reputation) goes with the account.
    db.execute(delete(User).where(User.id == uid))
    db.expunge(user)


def erase_due(db: Session) -> int:
    """Erase accounts closed more than 30 days ago, one at a time. Run by the hourly clean-up.

    Each account is locked while it's erased, and skipped by any other worker, so no account
    is erased twice.
    """
    erased = 0
    while True:
        user = db.scalar(
            select(User)
            .where(User.status == "closed", User.deletion_requested_at < _now() - ERASE_AFTER)
            .order_by(User.deletion_requested_at)
            .limit(1)
            .with_for_update(skip_locked=True, of=User)
        )
        if user is None:
            return erased
        erase(db, user)
        db.commit()
        erased += 1


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def export(db: Session, user: User) -> dict[str, Any]:
    """Everything Scolia holds about the person, as JSON (GDPR and NDPA access requests)."""
    uid = user.id
    profile = user.profile

    def usernames(ids_query) -> list[str]:
        return list(db.scalars(select(Profile.username).where(Profile.user_id.in_(ids_query))))

    def slug(community_id: uuid.UUID | None) -> str | None:
        found = db.get(Community, community_id) if community_id else None
        return found.slug if found else None

    reputation = db.get(UserReputation, uid)
    preferences = db.get(NotificationPreference, uid)
    return {
        "exported_at": _now().isoformat(),
        "account": {
            "email": user.email,
            "role": user.role,
            "created_at": _iso(user.created_at),
            "email_verified_at": _iso(user.email_verified_at),
            "age_confirmed_at": _iso(user.age_confirmed_at),
        },
        "policies_accepted": [
            {"policy": p.policy, "version": p.version, "accepted_at": _iso(p.accepted_at)}
            for p in db.scalars(select(PolicyAcceptance).where(PolicyAcceptance.user_id == uid))
        ],
        "profile": None
        if profile is None
        else {
            "username": profile.username,
            "display_name": profile.display_name,
            "bio": profile.bio,
            "institution": profile.institution,
            "interests": [interest.name for interest in profile.interests],
            "created_at": _iso(profile.created_at),
        },
        "posts": [
            {
                "id": str(p.id),
                "community": slug(p.community_id),
                "status": p.status,
                "body": p.body,
                "created_at": _iso(p.created_at),
                "edited_at": _iso(p.edited_at),
            }
            for p in db.scalars(select(Post).where(Post.author_id == uid).order_by(Post.created_at))
        ],
        "replies": [
            {
                "id": str(c.id),
                "post_id": str(c.post_id),
                "reply_to": str(c.parent_id) if c.parent_id else None,
                "status": c.status,
                "body": c.body,
                "created_at": _iso(c.created_at),
                "edited_at": _iso(c.edited_at),
            }
            for c in db.scalars(
                select(Comment).where(Comment.author_id == uid).order_by(Comment.created_at)
            )
        ],
        "questions": [
            {
                "id": str(q.id),
                "community": slug(q.community_id),
                "status": q.status,
                "title": q.title,
                "body": q.body,
                "score": q.score,
                "created_at": _iso(q.created_at),
                "edited_at": _iso(q.edited_at),
            }
            for q in db.scalars(
                select(Question).where(Question.author_id == uid).order_by(Question.created_at)
            )
        ],
        "answers": [
            {
                "id": str(a.id),
                "question_id": str(a.question_id),
                "status": a.status,
                "body": a.body,
                "score": a.score,
                "created_at": _iso(a.created_at),
                "edited_at": _iso(a.edited_at),
            }
            for a in db.scalars(
                select(Answer).where(Answer.author_id == uid).order_by(Answer.created_at)
            )
        ],
        # Each file's details; the files themselves download from their pages.
        "resources": [
            {
                "id": str(r.id),
                "title": r.title,
                "description": r.body,
                "category": r.category,
                "community": slug(r.community_id),
                "status": r.status,
                "downloads": r.download_count,
                "rights_confirmed_at": _iso(r.rights_confirmed_at),
                "created_at": _iso(r.created_at),
                "file": {
                    "name": r.file.name,
                    "type": r.file.kind,
                    "size": r.file.size,
                    "sha256": r.file.sha256,
                    "status": r.file.status,
                },
            }
            for r in db.scalars(
                select(Resource).where(Resource.author_id == uid).order_by(Resource.created_at)
            )
        ],
        "marked_insightful": [
            str(post_id)
            for post_id in db.scalars(select(Reaction.post_id).where(Reaction.user_id == uid))
        ],
        "bookmarks": [
            str(post_id)
            for post_id in db.scalars(select(Bookmark.post_id).where(Bookmark.user_id == uid))
        ],
        "votes": [
            {"question_id": str(target), "value": value}
            for target, value in db.execute(
                select(QuestionVote.question_id, QuestionVote.value).where(
                    QuestionVote.user_id == uid
                )
            ).all()
        ]
        + [
            {"answer_id": str(target), "value": value}
            for target, value in db.execute(
                select(AnswerVote.answer_id, AnswerVote.value).where(AnswerVote.user_id == uid)
            ).all()
        ],
        "following": usernames(select(Follow.followee_id).where(Follow.follower_id == uid)),
        "followers": usernames(select(Follow.follower_id).where(Follow.followee_id == uid)),
        "blocked": usernames(select(Block.blocked_id).where(Block.blocker_id == uid)),
        "communities": [
            {"community": slug(m.community_id), "role": m.role, "joined_at": _iso(m.joined_at)}
            for m in db.scalars(select(CommunityMember).where(CommunityMember.user_id == uid))
        ],
        "reports_made": [
            {
                "target_type": r.target_type,
                "target_id": str(r.target_id),
                "reason": r.reason,
                "details": r.details,
                "status": r.status,
                "created_at": _iso(r.created_at),
            }
            for r in db.scalars(select(Report).where(Report.reporter_id == uid))
        ],
        "appeals": [
            {
                "decision": str(a.action_id),
                "reason": a.reason,
                "status": a.status,
                "created_at": _iso(a.created_at),
                "decided_at": _iso(a.decided_at),
            }
            for a in db.scalars(select(Appeal).where(Appeal.appellant_id == uid))
        ],
        "notifications": [
            {"kind": n.kind, "created_at": _iso(n.created_at), "read": n.read_at is not None}
            for n in db.scalars(
                select(Notification)
                .where(Notification.recipient_id == uid)
                .order_by(Notification.created_at)
            )
        ],
        "notification_settings": None
        if preferences is None
        else {
            "replies": preferences.replies,
            "answers": preferences.answers,
            "accepted": preferences.accepted,
            "follows": preferences.follows,
        },
        "reputation": {
            "total": reputation.total if reputation else 0,
            "events": [
                {
                    "kind": e.kind,
                    "points": e.points,
                    "source_type": e.source_type,
                    "source_id": str(e.source_id),
                    "created_at": _iso(e.created_at),
                }
                for e in db.scalars(
                    select(ReputationEvent)
                    .where(ReputationEvent.user_id == uid)
                    .order_by(ReputationEvent.created_at)
                )
            ],
        },
        "sessions": [
            {
                "created_at": _iso(s.created_at),
                "last_seen_at": _iso(s.last_seen_at),
                "expires_at": _iso(s.expires_at),
            }
            for s in db.scalars(select(AuthSession).where(AuthSession.user_id == uid))
        ],
    }
