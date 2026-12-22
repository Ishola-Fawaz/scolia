"""Communities: open groups anyone can join (docs/ARCHITECTURE.md 8.3)."""

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.modules.communities.models import Community, CommunityMember
from app.modules.communities.schemas import CommunityIn, CommunityOut, CommunityRef, CommunityViewer
from app.modules.reputation.service import total
from app.modules.users.models import User

NOT_FOUND = AppError(404, "not_found", "This community doesn't exist.")


def ref(community: Community | None) -> CommunityRef | None:
    if community is None:
        return None
    return CommunityRef(slug=community.slug, name=community.name, symbol=community.symbol)


def to_out(db: Session, communities: list[Community], viewer: User | None) -> list[CommunityOut]:
    roles: dict = {}
    if viewer is not None and communities:
        roles = dict(
            db.execute(
                select(CommunityMember.community_id, CommunityMember.role).where(
                    CommunityMember.user_id == viewer.id,
                    CommunityMember.community_id.in_([c.id for c in communities]),
                )
            ).all()
        )
    return [
        CommunityOut(
            slug=c.slug,
            name=c.name,
            symbol=c.symbol,
            description=c.description,
            member_count=c.member_count,
            created_at=c.created_at,
            viewer=CommunityViewer(member=c.id in roles, role=roles.get(c.id)),
        )
        for c in communities
    ]


def list_communities(db: Session, q: str | None, mine: User | None) -> list[Community]:
    query = select(Community)
    if q:
        pattern = (
            "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        )
        query = query.where(Community.name.ilike(pattern) | Community.description.ilike(pattern))
    if mine is not None:
        query = query.join(
            CommunityMember,
            (CommunityMember.community_id == Community.id) & (CommunityMember.user_id == mine.id),
        )
    return list(
        db.scalars(query.order_by(Community.member_count.desc(), Community.name).limit(100))
    )


def get(db: Session, slug: str) -> Community:
    community = db.scalar(select(Community).where(Community.slug == slug.lower()))
    if community is None:
        raise NOT_FOUND
    return community


def create(db: Session, user: User, data: CommunityIn) -> Community:
    needed = get_settings().create_community_reputation
    if not user.is_moderator and total(db, user.id) < needed:
        raise AppError(
            403,
            "not_enough_reputation",
            f"You need {needed} reputation to start a community.",
        )
    if db.scalar(select(Community.id).where(Community.slug == data.slug)):
        raise AppError(
            409, "slug_taken", "That address is taken.", {"slug": "That address is taken."}
        )
    community = Community(
        slug=data.slug,
        name=data.name,
        description=data.description,
        symbol=data.name[0].upper(),
        created_by_id=user.id,
        member_count=1,
    )
    db.add(community)
    db.flush()
    db.add(CommunityMember(community_id=community.id, user_id=user.id, role="moderator"))
    db.commit()
    db.refresh(community)
    return community


def join(db: Session, user: User, slug: str) -> Community:
    community = get(db, slug)
    added = db.execute(
        insert(CommunityMember)
        .values(community_id=community.id, user_id=user.id)
        .on_conflict_do_nothing()
        .returning(CommunityMember.user_id)
    ).first()
    if added:
        db.execute(
            update(Community)
            .where(Community.id == community.id)
            .values(member_count=Community.member_count + 1)
        )
    db.commit()
    db.refresh(community)
    return community


def leave(db: Session, user: User, slug: str) -> Community:
    community = get(db, slug)
    membership = db.get(CommunityMember, (community.id, user.id))
    if membership is not None:
        db.delete(membership)
        db.execute(
            update(Community)
            .where(Community.id == community.id)
            .values(member_count=Community.member_count - 1)
        )
        db.commit()
        db.refresh(community)
    return community


def is_member(db: Session, community: Community, user: User) -> bool:
    return db.get(CommunityMember, (community.id, user.id)) is not None


def for_posting(db: Session, user: User, slug: str | None) -> Community | None:
    """The community someone is posting into; they must have joined it."""
    if not slug:
        return None
    community = get(db, slug)
    if not is_member(db, community, user):
        raise AppError(
            403, "not_a_member", "Join this community to post in it.", {"community": "Join first."}
        )
    return community
