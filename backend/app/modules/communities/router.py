from fastapi import APIRouter, status

from app.core.rate_limit import limit
from app.modules.auth.dependencies import Db, Member, OptionalSession
from app.modules.communities import service
from app.modules.communities.schemas import CommunityIn, CommunityOut, ModeratorOut, RulesIn
from app.modules.posts import service as posts
from app.modules.posts.models import Post
from app.modules.posts.schemas import PostPage

router = APIRouter(tags=["communities"])


@router.get("/communities")
def list_communities(
    db: Db, session: OptionalSession, q: str | None = None, mine: bool = False
) -> list[CommunityOut]:
    viewer = session.user if session else None
    if mine and viewer is None:
        return []
    found = service.list_communities(db, q, viewer if mine else None)
    return service.to_out(db, found, viewer)


@router.post("/communities", status_code=status.HTTP_201_CREATED)
def create_community(data: CommunityIn, user: Member, db: Db) -> CommunityOut:
    limit(f"community:{user.id}", 5, 86400)
    return service.to_out(db, [service.create(db, user, data)], user)[0]


@router.get("/communities/{slug}")
def get_community(slug: str, db: Db, session: OptionalSession) -> CommunityOut:
    viewer = session.user if session else None
    return service.to_out(db, [service.get(db, slug)], viewer)[0]


@router.put("/communities/{slug}/membership")
def join(slug: str, user: Member, db: Db) -> CommunityOut:
    return service.to_out(db, [service.join(db, user, slug)], user)[0]


@router.delete("/communities/{slug}/membership")
def leave(slug: str, user: Member, db: Db) -> CommunityOut:
    return service.to_out(db, [service.leave(db, user, slug)], user)[0]


@router.put("/communities/{slug}/rules")
def set_rules(slug: str, data: RulesIn, user: Member, db: Db) -> CommunityOut:
    return service.to_out(db, [service.set_rules(db, user, slug, data.rules)], user)[0]


@router.get("/communities/{slug}/moderators")
def moderators(slug: str, db: Db) -> list[ModeratorOut]:
    return service.moderators(db, slug)


@router.put("/communities/{slug}/moderators/{username}")
def add_moderator(slug: str, username: str, user: Member, db: Db) -> list[ModeratorOut]:
    limit(f"moderators:{user.id}", 60, 3600)
    return service.set_moderator(db, user, slug, username, on=True)


@router.delete("/communities/{slug}/moderators/{username}")
def remove_moderator(slug: str, username: str, user: Member, db: Db) -> list[ModeratorOut]:
    limit(f"moderators:{user.id}", 60, 3600)
    return service.set_moderator(db, user, slug, username, on=False)


@router.get("/communities/{slug}/posts")
def community_posts(
    slug: str, db: Db, session: OptionalSession, cursor: str | None = None
) -> PostPage:
    viewer = session.user if session else None
    community = service.get(db, slug)
    query = posts.visible_posts(viewer).where(Post.community_id == community.id)
    return posts.page(db, query, cursor, viewer)
