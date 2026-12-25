"""Copyright notices and counter-notices (ARCHITECTURE.md 10.3).

Rights holders send a notice through a public form; no account is needed. Admins, not
moderators, handle notices. Taking a resource down removes it, blocks the same file from
being uploaded again, tells the uploader, and gives them a strike: two strikes stop uploads,
three suspend the account (the numbers are settings). The uploader can send a counter-notice,
which goes to the rights holder; an admin can then restore the resource, which withdraws
the strike and unblocks the file.

This is the engineering side of the process. The Copyright Policy that explains it needs a
lawyer's review before launch, and a US DMCA agent must be registered if Scolia relies on
DMCA safe harbour.
"""

import re
import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.integrations.email import send_email
from app.jobs.queue import Retry, enqueue, task
from app.modules.copyright.models import CopyrightNotice, CopyrightStrike, CounterNotice
from app.modules.copyright.schemas import (
    CounterNoticeAdminOut,
    CounterNoticeIn,
    NoticeAdminOut,
    NoticeIn,
    NoticeResource,
)
from app.modules.files.models import BlockedFile
from app.modules.files.service import active_strikes
from app.modules.moderation.models import ModerationAction, Report
from app.modules.moderation.schemas import CopyrightDecision, CounterNoticeOut
from app.modules.notifications.service import notify_moderation
from app.modules.profiles.models import Profile
from app.modules.resources.models import Resource
from app.modules.users.models import AuthSession, User

_UUID = re.compile(r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}")
GONE = AppError(409, "resource_gone", "This resource has already been deleted.")


def _now() -> datetime:
    return datetime.now(UTC)


def reference(notice: CopyrightNotice) -> str:
    return notice.id.hex[:8].upper()


def _username(db: Session, user_id: uuid.UUID | None) -> str | None:
    if user_id is None:
        return None
    return db.scalar(select(Profile.username).where(Profile.user_id == user_id))


# Rights holders


def submit(db: Session, data: NoticeIn) -> str:
    """Record a notice and return its reference."""
    match = _UUID.search(data.resource)
    resource = db.get(Resource, uuid.UUID(match.group())) if match else None
    if resource is None or resource.status != "published" or resource.file.status != "available":
        message = "Paste the link to a resource in Scolia's library."
        raise AppError(422, "validation_error", message, {"resource": message})
    email = data.claimant_email.lower()
    existing = db.scalar(
        select(CopyrightNotice).where(
            CopyrightNotice.resource_id == resource.id,
            CopyrightNotice.claimant_email == email,
            CopyrightNotice.status == "open",
        )
    )
    if existing is not None:
        return reference(existing)
    notice = CopyrightNotice(
        resource_id=resource.id,
        resource_title=resource.title,
        claimant_name=data.claimant_name,
        claimant_email=email,
        relationship=data.relationship,
        work=data.work,
        signature=data.signature,
    )
    db.add(notice)
    db.flush()
    if get_settings().copyright_email:
        enqueue(db, "copyright.received", notice_id=str(notice.id))
    db.commit()
    return reference(notice)


# Admins


def _admin_out(db: Session, notice: CopyrightNotice) -> NoticeAdminOut:
    resource = db.get(Resource, notice.resource_id) if notice.resource_id else None
    counter = db.scalar(select(CounterNotice).where(CounterNotice.notice_id == notice.id))
    return NoticeAdminOut(
        id=notice.id,
        reference=reference(notice),
        status=notice.status,
        created_at=notice.created_at,
        claimant_name=notice.claimant_name,
        claimant_email=notice.claimant_email,
        relationship=notice.relationship,
        work=notice.work,
        signature=notice.signature,
        resource_title=notice.resource_title,
        resource=NoticeResource(
            id=resource.id,
            title=resource.title,
            status=resource.status,
            uploader=_username(db, resource.author_id) or "unknown",
            uploader_strikes=active_strikes(db, resource.author_id),
        )
        if resource is not None and resource.status != "deleted"
        else None,
        note=notice.note,
        handled_by=_username(db, notice.handled_by_id),
        handled_at=notice.handled_at,
        counter_notice=CounterNoticeAdminOut(
            name=counter.name,
            contact=counter.contact,
            statement=counter.statement,
            created_at=counter.created_at,
        )
        if counter
        else None,
    )


def notices(db: Session) -> list[NoticeAdminOut]:
    """Open notices, oldest first, then the 50 handled most recently."""
    waiting = db.scalars(
        select(CopyrightNotice)
        .where(CopyrightNotice.status == "open")
        .order_by(CopyrightNotice.created_at)
        .limit(200)
    )
    handled = db.scalars(
        select(CopyrightNotice)
        .where(CopyrightNotice.status != "open")
        .order_by(CopyrightNotice.handled_at.desc())
        .limit(50)
    )
    return [_admin_out(db, n) for n in [*waiting, *handled]]


def _notice(db: Session, notice_id: uuid.UUID, status: str) -> CopyrightNotice:
    notice = db.get(CopyrightNotice, notice_id)
    if notice is None:
        raise AppError(404, "not_found", "There's no such notice.")
    if notice.status != status:
        raise AppError(409, "already_handled", "This notice was already handled.")
    return notice


def _handled(notice: CopyrightNotice, admin: User, status: str, note: str) -> None:
    notice.status, notice.note = status, note or None
    notice.handled_by_id, notice.handled_at = admin.id, _now()


def takedown(db: Session, admin: User, notice_id: uuid.UUID, note: str) -> None:
    notice = _notice(db, notice_id, "open")
    resource = db.get(Resource, notice.resource_id) if notice.resource_id else None
    if resource is None or resource.status == "deleted":
        raise GONE
    resource.status = "removed"
    entry = ModerationAction(
        moderator_id=admin.id,
        target_type="resource",
        target_id=resource.id,
        action="takedown",
        note=note or None,
    )
    db.add(entry)
    db.flush()
    # Every open notice about it asked for the same thing; one strike covers them.
    same = list(
        db.scalars(
            select(CopyrightNotice).where(
                CopyrightNotice.resource_id == resource.id, CopyrightNotice.status == "open"
            )
        )
    )
    for each in same:
        _handled(each, admin, "actioned", note)
        each.action_id = entry.id
        enqueue(db, "copyright.taken_down", notice_id=str(each.id))
    db.execute(
        insert(BlockedFile)
        .values(sha256=resource.file.sha256, notice_id=notice.id)
        .on_conflict_do_nothing()
    )
    db.add(CopyrightStrike(user_id=resource.author_id, notice_id=notice.id))
    db.execute(
        update(Report)
        .where(
            Report.target_type == "resource",
            Report.target_id == resource.id,
            Report.status == "open",
        )
        .values(status="actioned", resolved_by_id=admin.id, resolved_at=_now())
    )
    notify_moderation(
        db, recipient_id=resource.author_id, kind="copyright_removed", action_id=entry.id
    )
    db.flush()
    _suspend_repeat_infringer(db, admin, resource.author)
    db.commit()


def _suspend_repeat_infringer(db: Session, admin: User, user: User) -> None:
    if user.status != "active" or user.is_moderator:
        return
    if active_strikes(db, user.id) < get_settings().copyright_strikes_suspend:
        return
    user.status = "suspended"
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    db.add(
        ModerationAction(
            moderator_id=admin.id,
            target_type="user",
            target_id=user.id,
            action="suspend",
            note="Repeated copyright notices.",
        )
    )


def reject(db: Session, admin: User, notice_id: uuid.UUID, note: str) -> None:
    notice = _notice(db, notice_id, "open")
    _handled(notice, admin, "rejected", note)
    enqueue(db, "copyright.rejected", notice_id=str(notice.id))
    db.commit()


def restore(db: Session, admin: User, notice_id: uuid.UUID, note: str) -> None:
    """Put a resource back after a counter-notice, or when the takedown was a mistake."""
    notice = _notice(db, notice_id, "actioned")
    resource = db.get(Resource, notice.resource_id) if notice.resource_id else None
    if resource is None or resource.status == "deleted":
        raise GONE
    if resource.status == "removed":
        resource.status = "published"
    taken_down_by = db.scalars(
        select(CopyrightNotice).where(CopyrightNotice.action_id == notice.action_id)
    )
    for each in taken_down_by:
        _handled(each, admin, "restored", note or (each.note or ""))
        db.execute(delete(BlockedFile).where(BlockedFile.notice_id == each.id))
        db.execute(
            update(CopyrightStrike)
            .where(CopyrightStrike.notice_id == each.id, CopyrightStrike.withdrawn_at.is_(None))
            .values(withdrawn_at=_now())
        )
    db.add(
        ModerationAction(
            moderator_id=admin.id,
            target_type="resource",
            target_id=resource.id,
            action="restore",
            note=note or None,
        )
    )
    if notice.action_id is not None:
        notify_moderation(
            db,
            recipient_id=resource.author_id,
            kind="copyright_restored",
            action_id=notice.action_id,
        )
    db.commit()


# Uploaders


def _takedown_notice(db: Session, entry: ModerationAction) -> CopyrightNotice | None:
    return db.scalar(
        select(CopyrightNotice)
        .where(CopyrightNotice.action_id == entry.id)
        .order_by(CopyrightNotice.created_at)
        .limit(1)
    )


def decision_details(db: Session, entry: ModerationAction) -> CopyrightDecision | None:
    notice = _takedown_notice(db, entry)
    if notice is None:
        return None
    counter = db.scalar(select(CounterNotice).where(CounterNotice.notice_id == notice.id))
    return CopyrightDecision(
        claimant=notice.claimant_name,
        work=notice.work,
        counter_notice=CounterNoticeOut(created_at=counter.created_at) if counter else None,
        restored=notice.status == "restored",
        can_counter=notice.status == "actioned" and counter is None,
    )


def counter_notice(db: Session, user: User, entry: ModerationAction, data: CounterNoticeIn) -> None:
    """The caller has checked the takedown was of this user's resource."""
    notice = _takedown_notice(db, entry)
    if notice is None or notice.status != "actioned":
        raise AppError(409, "not_appealable", "This takedown no longer applies.")
    if db.scalar(select(CounterNotice.id).where(CounterNotice.notice_id == notice.id)):
        raise AppError(409, "already_appealed", "You've already sent a counter-notice.")
    db.add(
        CounterNotice(
            notice_id=notice.id,
            uploader_id=user.id,
            name=data.name,
            contact=data.contact,
            statement=data.statement,
        )
    )
    enqueue(db, "copyright.counter_notice", notice_id=str(notice.id))
    if get_settings().copyright_email:
        enqueue(db, "copyright.counter_copy", notice_id=str(notice.id))
    db.commit()


# Emails. Jobs carry only the notice's ID and look up the rest when they run.


def _deliver(to: str, subject: str, body: str) -> None:
    if not send_email(to, subject, body):
        raise Retry("email not sent")


def _site() -> str:
    return get_settings().frontend_url.rstrip("/")


@task("copyright.received")
def deliver_received(db: Session, notice_id: str) -> None:
    notice = db.get(CopyrightNotice, uuid.UUID(notice_id))
    to = get_settings().copyright_email
    if notice is None or not to:
        return
    _deliver(
        to,
        f"Copyright notice {reference(notice)}",
        f'A copyright notice about "{notice.resource_title}" arrived. Review it in Scolia:\n\n'
        f"{_site()}/moderation?tab=copyright\n",
    )


@task("copyright.taken_down")
def deliver_taken_down(db: Session, notice_id: str) -> None:
    notice = db.get(CopyrightNotice, uuid.UUID(notice_id))
    if notice is None or notice.status != "actioned":
        return
    _deliver(
        notice.claimant_email,
        f"Your copyright notice {reference(notice)}",
        f'Scolia removed "{notice.resource_title}" after your notice, and the same file can\'t '
        "be uploaded again.\n\nIts uploader can send a counter-notice if they think this was "
        "a mistake. If they do, we'll send you a copy.\n",
    )


@task("copyright.rejected")
def deliver_rejected(db: Session, notice_id: str) -> None:
    notice = db.get(CopyrightNotice, uuid.UUID(notice_id))
    if notice is None or notice.status != "rejected":
        return
    why = f"\n\nThe reason: {notice.note}\n" if notice.note else "\n"
    _deliver(
        notice.claimant_email,
        f"Your copyright notice {reference(notice)}",
        f'Scolia didn\'t remove "{notice.resource_title}" after your notice.{why}\n'
        "You can send a new notice with more detail.\n",
    )


def _counter_body(notice: CopyrightNotice, counter: CounterNotice) -> str:
    return (
        f'The uploader of "{notice.resource_title}", which Scolia removed after notice '
        f"{reference(notice)}, sent this counter-notice:\n\n"
        f"Name: {counter.name}\nContact: {counter.contact}\n\n{counter.statement}\n\n"
        "They state in good faith that it was removed by mistake, and agree to their details "
        "being sent to the rights holder. Unless the rights holder says within 10 working days "
        "that they've started legal action about it, Scolia may put the resource back.\n"
    )


def _counter(db: Session, notice_id: str) -> tuple[CopyrightNotice, CounterNotice] | None:
    notice = db.get(CopyrightNotice, uuid.UUID(notice_id))
    counter = (
        db.scalar(select(CounterNotice).where(CounterNotice.notice_id == notice.id))
        if notice
        else None
    )
    return (notice, counter) if notice and counter else None


@task("copyright.counter_notice")
def deliver_counter_notice(db: Session, notice_id: str) -> None:
    """A copy to the rights holder, as the process requires."""
    found = _counter(db, notice_id)
    if found is not None:
        notice, counter = found
        subject = f"Counter-notice to your copyright notice {reference(notice)}"
        _deliver(notice.claimant_email, subject, _counter_body(notice, counter))


@task("copyright.counter_copy")
def deliver_counter_copy(db: Session, notice_id: str) -> None:
    found = _counter(db, notice_id)
    to = get_settings().copyright_email
    if found is not None and to:
        notice, counter = found
        subject = f"Counter-notice for copyright notice {reference(notice)}"
        _deliver(to, subject, _counter_body(notice, counter))
