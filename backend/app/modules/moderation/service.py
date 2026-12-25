"""Reports, moderators' decisions, appeals and the log of every decision (ARCHITECTURE.md 8.4).

Scolia's moderators work through reports. A community's own moderators can remove what's
posted in it. The member a decision affects is told, without the moderator being named, and
can appeal it once; someone other than the moderator who decided reviews the appeal. Every
decision, and every appeal's outcome, stays in the log.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.orm import Session

from app.core import pagination
from app.core.exceptions import AppError
from app.core.security import verify_password
from app.modules.accounts.service import erase
from app.modules.communities.models import Community
from app.modules.communities.service import moderates
from app.modules.copyright import service as copyright
from app.modules.copyright.schemas import CounterNoticeIn
from app.modules.moderation.models import Appeal, ModerationAction, Report
from app.modules.moderation.schemas import (
    AppealDecisionIn,
    AppealIn,
    AppealOut,
    AppealQueueItem,
    DecisionOut,
    LogEntry,
    LogPage,
    RemovalIn,
    ReportIn,
    ReportOut,
    ResolveIn,
    SuspensionAppealIn,
)
from app.modules.notifications.service import notify_moderation
from app.modules.posts.models import Comment, Post
from app.modules.profiles.models import Profile
from app.modules.questions.models import Answer, Question
from app.modules.questions.service import reinstate, withdraw_answer
from app.modules.reputation import service as reputation
from app.modules.resources.models import Resource
from app.modules.users.models import DELETED_ACCOUNT_ID, AuthSession, User

TARGET_GONE = AppError(404, "not_found", "That content doesn't exist or was already removed.")
NO_DECISION = AppError(404, "not_found", "There's no such decision about your account.")
LOG_PAGE_SIZE = 50
APPEALABLE = ("remove", "suspend")


def _now() -> datetime:
    return datetime.now(UTC)


Content = Post | Comment | Question | Answer | Resource
_MODELS = {
    "post": Post,
    "comment": Comment,
    "question": Question,
    "answer": Answer,
    "resource": Resource,
    "user": User,
}


def _target(db: Session, target_type: str, target_id: uuid.UUID) -> Content | User | None:
    return db.get(_MODELS[target_type], target_id)


def _author_id(target: Content | User) -> uuid.UUID:
    return target.id if isinstance(target, User) else target.author_id


def _excerpt(target: Content | User | None, length: int = 280) -> str | None:
    if target is None:
        return None
    if isinstance(target, User):
        return f"@{target.profile.username}" if target.profile else None
    text = target.body[:length]
    if isinstance(target, Question | Resource):
        text = f"{target.title}\n\n{text}".strip()
    return text or None


def _username(db: Session, user_id: uuid.UUID | None) -> str | None:
    if user_id is None:
        return None
    return db.scalar(select(Profile.username).where(Profile.user_id == user_id))


# Reports


def report(db: Session, reporter: User, data: ReportIn) -> None:
    if data.target_type == "user":
        if not data.username:
            raise AppError(422, "validation_error", "Say which account you're reporting.")
        profile = db.scalar(select(Profile).where(Profile.username == data.username.lower()))
        target = profile.user if profile else None
    else:
        if data.target_id is None:
            raise AppError(422, "validation_error", "Say what you're reporting.")
        if data.reason == "underage":
            raise AppError(422, "validation_error", "Only an account can be reported as under 16.")
        target = _target(db, data.target_type, data.target_id)
    live = target is not None and (
        target.status == "active" if isinstance(target, User) else target.status == "published"
    )
    if not live or (isinstance(target, User) and target.id == DELETED_ACCOUNT_ID):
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
        author = excerpt = post_id = question_id = resource_id = None
        state = "missing"
        if isinstance(target, User):
            author = target.profile.username if target.profile else None
            excerpt = target.profile.bio if target.profile else None
            state = target.status
        elif target is not None:
            author = target.author.profile.username
            excerpt = target.body[:280]
            if isinstance(target, Question | Resource):
                excerpt = f"{target.title}\n\n{excerpt}".strip()
            state = target.status
            if isinstance(target, Post | Comment):
                post_id = target.id if isinstance(target, Post) else target.post_id
            elif isinstance(target, Resource):
                resource_id = target.id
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
                resource_id=resource_id,
                open_reports_on_target=counts.get(r.target_id, 1),
            )
        )
    return out


# Decisions


def _remove(db: Session, target: Content) -> None:
    """Hide content and undo what it counted, whoever removes it."""
    if target.status != "published":
        return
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


def _restore(db: Session, target: Content) -> bool:
    """Undo a removal, when an appeal succeeds."""
    if target.status != "removed":
        return False
    target.status = "published"
    if isinstance(target, Question | Answer):
        reinstate(db, target)
    elif isinstance(target, Comment):
        db.execute(
            update(Post)
            .where(Post.id == target.post_id)
            .values(comment_count=Post.comment_count + 1)
        )
    return True


def _close_reports(
    db: Session, target_type: str, target_id: uuid.UUID, outcome: str, moderator: User
) -> None:
    """One decision closes every open report about the same thing."""
    db.execute(
        update(Report)
        .where(
            Report.target_type == target_type,
            Report.target_id == target_id,
            Report.status == "open",
        )
        .values(status=outcome, resolved_by_id=moderator.id, resolved_at=_now())
    )


def _record(
    db: Session,
    moderator: User,
    action: str,
    target_type: str,
    target_id: uuid.UUID,
    *,
    note: str | None = None,
    report_id: uuid.UUID | None = None,
    community_id: uuid.UUID | None = None,
) -> ModerationAction:
    entry = ModerationAction(
        moderator_id=moderator.id,
        report_id=report_id,
        community_id=community_id,
        target_type=target_type,
        target_id=target_id,
        action=action,
        note=note or None,
    )
    db.add(entry)
    db.flush()  # gives it its id, for the notice
    return entry


def resolve(db: Session, moderator: User, report_id: uuid.UUID, data: ResolveIn) -> None:
    report = db.get(Report, report_id)
    if report is None or report.status != "open":
        raise AppError(404, "not_found", "This report was already handled.")
    target = _target(db, report.target_type, report.target_id)
    if data.action == "remove" and not isinstance(target, Content):
        raise AppError(422, "wrong_action", "Only content can be removed; accounts are suspended.")
    if data.action in ("suspend", "close"):
        if not isinstance(target, User):
            raise AppError(422, "wrong_action", "Only accounts can be suspended or closed.")
        if target.id == moderator.id or target.is_moderator:
            raise AppError(403, "not_allowed", "Moderators can't suspend or close moderators.")
    if data.action == "close" and report.reason != "underage":
        raise AppError(
            422, "wrong_action", "Only an account reported as under 16 is closed this way."
        )
    _close_reports(
        db,
        report.target_type,
        report.target_id,
        "dismissed" if data.action == "dismiss" else "actioned",
        moderator,
    )
    entry = _record(
        db,
        moderator,
        data.action,
        report.target_type,
        report.target_id,
        note=data.note,
        report_id=report.id,
    )
    if data.action == "remove":
        _remove(db, target)
        notify_moderation(
            db, recipient_id=target.author_id, kind="content_removed", action_id=entry.id
        )
    elif data.action == "suspend":
        target.status = "suspended"
        db.execute(delete(AuthSession).where(AuthSession.user_id == target.id))
    elif data.action == "close":
        # Someone under 16 can't hold an account (ARCHITECTURE.md 10.2): erased at once.
        erase(db, target)
    db.commit()


def _community_of(db: Session, target: Content) -> uuid.UUID | None:
    if isinstance(target, Post | Question | Resource):
        return target.community_id
    if isinstance(target, Comment):
        return db.scalar(select(Post.community_id).where(Post.id == target.post_id))
    return db.scalar(select(Question.community_id).where(Question.id == target.question_id))


def community_remove(db: Session, moderator: User, slug: str, data: RemovalIn) -> None:
    """A community's moderator removes something posted in their community."""
    community = db.scalar(select(Community).where(Community.slug == slug))
    if community is None:
        raise AppError(404, "not_found", "This community doesn't exist.")
    if not (moderator.is_moderator or moderates(db, community, moderator)):
        raise AppError(403, "not_allowed", "Only this community's moderators can remove posts.")
    target = _target(db, data.target_type, data.target_id)
    if target is None or target.status != "published" or _community_of(db, target) != community.id:
        raise TARGET_GONE
    if target.author_id == moderator.id:
        raise AppError(422, "own_content", "Delete your own posts instead.")
    _remove(db, target)
    _close_reports(db, data.target_type, target.id, "actioned", moderator)
    entry = _record(
        db,
        moderator,
        "remove",
        data.target_type,
        target.id,
        note=data.note,
        community_id=community.id,
    )
    notify_moderation(db, recipient_id=target.author_id, kind="content_removed", action_id=entry.id)
    db.commit()


# Appeals


def _appeal_out(appeal: Appeal) -> AppealOut:
    return AppealOut(
        status=appeal.status,
        reason=appeal.reason,
        created_at=appeal.created_at,
        decision_note=appeal.decision_note,
        decided_at=appeal.decided_at,
    )


def _still_in_force(entry: ModerationAction, target: Content | User | None) -> bool:
    if entry.action in ("remove", "takedown"):
        return isinstance(target, Content) and target.status == "removed"
    return entry.action == "suspend" and isinstance(target, User) and target.status == "suspended"


def _decision_out(
    db: Session, entry: ModerationAction, target: Content | User | None, appeal: Appeal | None
) -> DecisionOut:
    community = db.get(Community, entry.community_id) if entry.community_id else None
    return DecisionOut(
        id=entry.id,
        action=entry.action,
        target_type=entry.target_type,
        excerpt=None if isinstance(target, User) else _excerpt(target),
        note=entry.note,
        community=community.name if community else None,
        created_at=entry.created_at,
        can_appeal=entry.action in APPEALABLE and appeal is None and _still_in_force(entry, target),
        appeal=_appeal_out(appeal) if appeal else None,
        # A takedown isn't appealed: its uploader can send a counter-notice instead.
        copyright=copyright.decision_details(db, entry) if entry.action == "takedown" else None,
    )


def _decision_about(
    db: Session, user: User, action_id: uuid.UUID
) -> tuple[ModerationAction, Content | User | None, Appeal | None]:
    """A decision about the user's own content or account, or NO_DECISION."""
    entry = db.get(ModerationAction, action_id)
    if entry is None or entry.action not in (*APPEALABLE, "takedown"):
        raise NO_DECISION
    target = _target(db, entry.target_type, entry.target_id)
    if target is None or _author_id(target) != user.id:
        raise NO_DECISION
    return entry, target, db.scalar(select(Appeal).where(Appeal.action_id == entry.id))


def decision(db: Session, user: User, action_id: uuid.UUID) -> DecisionOut:
    return _decision_out(db, *_decision_about(db, user, action_id))


def appeal(db: Session, user: User, action_id: uuid.UUID, data: AppealIn) -> DecisionOut:
    entry, target, existing = _decision_about(db, user, action_id)
    if entry.action not in APPEALABLE:
        raise AppError(409, "not_appealable", "Send a counter-notice instead.")
    if existing is not None:
        raise AppError(409, "already_appealed", "You've already appealed this decision.")
    if not _still_in_force(entry, target):
        raise AppError(409, "not_appealable", "This decision no longer applies.")
    filed = Appeal(action_id=entry.id, appellant_id=user.id, reason=data.reason)
    db.add(filed)
    db.commit()
    return _decision_out(db, entry, target, filed)


def counter_notice(
    db: Session, user: User, action_id: uuid.UUID, data: CounterNoticeIn
) -> DecisionOut:
    """The uploader of a resource taken down for copyright says it was a mistake."""
    entry, target, existing = _decision_about(db, user, action_id)
    if entry.action != "takedown":
        raise NO_DECISION
    copyright.counter_notice(db, user, entry, data)
    return _decision_out(db, entry, target, existing)


def appeal_suspension(db: Session, data: SuspensionAppealIn) -> None:
    """A suspended member can't sign in, so their password proves the appeal is theirs."""
    user = db.scalar(select(User).where(User.email == data.email, User.id != DELETED_ACCOUNT_ID))
    if not verify_password(user.password_hash if user else None, data.password) or user is None:
        raise AppError(401, "invalid_credentials", "That email and password don't match.")
    if user.status != "suspended":
        raise AppError(409, "not_suspended", "This account isn't suspended.")
    entry = db.scalar(
        select(ModerationAction)
        .where(
            ModerationAction.target_type == "user",
            ModerationAction.target_id == user.id,
            ModerationAction.action == "suspend",
        )
        .order_by(ModerationAction.created_at.desc())
        .limit(1)
    )
    if entry is None:
        raise AppError(409, "not_appealable", "Contact support about this suspension.")
    existing = db.scalar(select(Appeal).where(Appeal.action_id == entry.id))
    if existing is not None:
        if existing.status == "upheld":
            raise AppError(
                409, "already_appealed", "Your appeal was reviewed, and the suspension stands."
            )
        raise AppError(
            409, "already_appealed", "You've already appealed. A moderator will review it."
        )
    db.add(Appeal(action_id=entry.id, appellant_id=user.id, reason=data.reason))
    db.commit()


def appeals(db: Session, reviewer: User) -> list[AppealQueueItem]:
    """Open appeals, oldest first."""
    out = []
    for found in db.scalars(
        select(Appeal).where(Appeal.status == "open").order_by(Appeal.created_at).limit(100)
    ):
        entry = db.get(ModerationAction, found.action_id)
        target = _target(db, entry.target_type, entry.target_id)
        out.append(
            AppealQueueItem(
                id=found.id,
                reason=found.reason,
                created_at=found.created_at,
                appellant=_username(db, found.appellant_id),
                decision=_decision_out(db, entry, target, found),
                decided_by=_username(db, entry.moderator_id),
                own_decision=entry.moderator_id == reviewer.id,
            )
        )
    return out


def _no_one_else(db: Session, reviewer: User) -> bool:
    """An admin may review their own decision only when no other moderator could."""
    if reviewer.role != "admin":
        return False
    others = db.scalar(
        select(func.count())
        .select_from(User)
        .where(
            User.role.in_(("moderator", "admin")),
            User.status == "active",
            User.id != reviewer.id,
        )
    )
    return not others


def decide(db: Session, reviewer: User, appeal_id: uuid.UUID, data: AppealDecisionIn) -> None:
    found = db.get(Appeal, appeal_id, with_for_update=True)
    if found is None or found.status != "open":
        raise AppError(404, "not_found", "This appeal was already decided.")
    entry = db.get(ModerationAction, found.action_id)
    if entry.moderator_id == reviewer.id and not _no_one_else(db, reviewer):
        raise AppError(
            403, "own_decision", "Another moderator has to review an appeal against your decision."
        )
    found.status = data.outcome
    found.decided_by_id = reviewer.id
    found.decision_note = data.note or None
    found.decided_at = _now()
    if data.outcome == "overturned":
        target = _target(db, entry.target_type, entry.target_id)
        if entry.action == "remove" and isinstance(target, Content) and _restore(db, target):
            _record(db, reviewer, "restore", entry.target_type, entry.target_id, note=data.note)
        elif (
            entry.action == "suspend" and isinstance(target, User) and target.status == "suspended"
        ):
            target.status = "active"
            _record(db, reviewer, "unsuspend", "user", target.id, note=data.note)
    if found.appellant_id is not None:
        notify_moderation(
            db, recipient_id=found.appellant_id, kind=f"appeal_{data.outcome}", action_id=entry.id
        )
    db.commit()


# The log


def _summary(db: Session, entry: ModerationAction) -> str | None:
    target = _target(db, entry.target_type, entry.target_id)
    if target is None:
        return "Erased account" if entry.target_type == "user" else None
    return _excerpt(target, 140)


def log(db: Session, cursor: str | None, action: str | None) -> LogPage:
    """Every decision, newest first, with its appeal if there was one."""
    query = select(ModerationAction)
    if action:
        query = query.where(ModerationAction.action == action)
    if cursor:
        when, last_id = pagination.decode(cursor)
        query = query.where(
            or_(
                ModerationAction.created_at < when,
                and_(ModerationAction.created_at == when, ModerationAction.id < last_id),
            )
        )
    entries = list(
        db.scalars(
            query.order_by(ModerationAction.created_at.desc(), ModerationAction.id.desc()).limit(
                LOG_PAGE_SIZE + 1
            )
        )
    )
    more = len(entries) > LOG_PAGE_SIZE
    entries = entries[:LOG_PAGE_SIZE]
    ids = [e.id for e in entries]
    found = {a.action_id: a for a in db.scalars(select(Appeal).where(Appeal.action_id.in_(ids)))}
    report_ids = [e.report_id for e in entries if e.report_id]
    reasons = dict(
        db.execute(select(Report.id, Report.reason).where(Report.id.in_(report_ids))).all()
    )
    slugs = dict(
        db.execute(
            select(Community.id, Community.slug).where(
                Community.id.in_([e.community_id for e in entries if e.community_id])
            )
        ).all()
    )
    return LogPage(
        items=[
            LogEntry(
                id=e.id,
                created_at=e.created_at,
                action=e.action,
                moderator=_username(db, e.moderator_id),
                community=slugs.get(e.community_id),
                target_type=e.target_type,
                target_id=e.target_id,
                target_summary=_summary(db, e),
                note=e.note,
                report_reason=reasons.get(e.report_id),
                appeal=_appeal_out(found[e.id]) if e.id in found else None,
            )
            for e in entries
        ],
        next_cursor=pagination.encode(entries[-1].created_at, entries[-1].id) if more else None,
    )
