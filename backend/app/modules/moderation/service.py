"""Basic reporting and a review queue (docs/ARCHITECTURE.md 8.4). Appeals come later."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.moderation.models import ModerationAction, Report
from app.modules.moderation.schemas import ReportIn, ReportOut, ResolveIn
from app.modules.posts.models import Comment, Post
from app.modules.profiles.models import Profile
from app.modules.questions.models import Answer, Question
from app.modules.questions.service import withdraw_answer
from app.modules.reputation import service as reputation
from app.modules.users.models import AuthSession, User

TARGET_GONE = AppError(404, "not_found", "That content doesn't exist or was already removed.")


def _now() -> datetime:
    return datetime.now(UTC)


Content = Post | Comment | Question | Answer


def _target(db: Session, target_type: str, target_id: uuid.UUID) -> Content | User | None:
    model = {
        "post": Post,
        "comment": Comment,
        "question": Question,
        "answer": Answer,
        "user": User,
    }[target_type]
    return db.get(model, target_id)


def _author_id(target: Content | User) -> uuid.UUID:
    return target.id if isinstance(target, User) else target.author_id


def report(db: Session, reporter: User, data: ReportIn) -> None:
    if data.target_type == "user":
        if not data.username:
            raise AppError(422, "validation_error", "Say which account you're reporting.")
        profile = db.scalar(select(Profile).where(Profile.username == data.username.lower()))
        target = profile.user if profile else None
    else:
        if data.target_id is None:
            raise AppError(422, "validation_error", "Say what you're reporting.")
        target = _target(db, data.target_type, data.target_id)
    live = target is not None and (
        target.status == "active" if isinstance(target, User) else target.status == "published"
    )
    if not live:
        raise TARGET_GONE
    if _author_id(target) == reporter.id:
        raise AppError(422, "own_content", "You can't report your own content.")
    duplicate = db.scalar(
        select(Report.id).where(
            Report.reporter_id == reporter.id,
            Report.target_type == data.target_type,
            Report.target_id == target.id,
            Report.status == "open",
        )
    )
    if duplicate is None:
        db.add(
            Report(
                reporter_id=reporter.id,
                target_type=data.target_type,
                target_id=target.id,
                reason=data.reason,
                details=data.details or None,
            )
        )
        db.commit()


def queue(db: Session) -> list[ReportOut]:
    reports = list(
        db.scalars(
            select(Report).where(Report.status == "open").order_by(Report.created_at).limit(100)
        )
    )
    counts = dict(
        db.execute(
            select(Report.target_id, func.count())
            .where(Report.status == "open")
            .group_by(Report.target_id)
        ).all()
    )
    out = []
    for r in reports:
        target = _target(db, r.target_type, r.target_id)
        reporter = db.get(User, r.reporter_id)
        author = excerpt = post_id = question_id = None
        state = "missing"
        if isinstance(target, User):
            author = target.profile.username if target.profile else None
            excerpt = target.profile.bio if target.profile else None
            state = target.status
        elif target is not None:
            author = target.author.profile.username
            excerpt = target.body[:280]
            if isinstance(target, Question):
                excerpt = f"{target.title}\n\n{excerpt}"
            state = target.status
            if isinstance(target, Post | Comment):
                post_id = target.id if isinstance(target, Post) else target.post_id
            else:
                question_id = target.id if isinstance(target, Question) else target.question_id
        out.append(
            ReportOut(
                id=r.id,
                target_type=r.target_type,
                target_id=r.target_id,
                reason=r.reason,
                details=r.details,
                created_at=r.created_at,
                reporter=reporter.profile.username if reporter and reporter.profile else "unknown",
                target_author=author,
                target_excerpt=excerpt,
                target_status=state,
                post_id=post_id,
                question_id=question_id,
                open_reports_on_target=counts.get(r.target_id, 1),
            )
        )
    return out


def resolve(db: Session, moderator: User, report_id: uuid.UUID, data: ResolveIn) -> None:
    report = db.get(Report, report_id)
    if report is None or report.status != "open":
        raise AppError(404, "not_found", "This report was already handled.")
    target = _target(db, report.target_type, report.target_id)
    if data.action == "remove":
        if not isinstance(target, Content):
            raise AppError(
                422, "wrong_action", "Only content can be removed; accounts are suspended."
            )
        if target.status == "published":
            target.status = "removed"
            # Removal reverses the reputation the content earned (docs/ARCHITECTURE.md 8.5).
            if isinstance(target, Question):
                reputation.revoke(db, "question", target.id)
            elif isinstance(target, Answer):
                withdraw_answer(db, target)
            elif isinstance(target, Comment):
                db.execute(
                    update(Post)
                    .where(Post.id == target.post_id)
                    .values(comment_count=Post.comment_count - 1)
                )
    elif data.action == "suspend":
        if not isinstance(target, User):
            raise AppError(422, "wrong_action", "Only accounts can be suspended.")
        if target.id == moderator.id or target.is_moderator:
            raise AppError(403, "not_allowed", "Moderators can't suspend moderators.")
        target.status = "suspended"
        db.execute(delete(AuthSession).where(AuthSession.user_id == target.id))
    outcome = "dismissed" if data.action == "dismiss" else "actioned"
    # One decision closes every open report about the same thing.
    db.execute(
        update(Report)
        .where(
            Report.target_type == report.target_type,
            Report.target_id == report.target_id,
            Report.status == "open",
        )
        .values(status=outcome, resolved_by_id=moderator.id, resolved_at=_now())
    )
    db.add(
        ModerationAction(
            moderator_id=moderator.id,
            report_id=report.id,
            target_type=report.target_type,
            target_id=report.target_id,
            action=data.action,
            note=data.note or None,
        )
    )
    db.commit()
