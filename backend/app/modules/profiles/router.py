from fastapi import APIRouter

from app.modules.auth.dependencies import Db, OptionalSession, VerifiedUser
from app.modules.posts import service as posts
from app.modules.posts.schemas import PostPage
from app.modules.profiles import service
from app.modules.profiles.schemas import InterestOut, ProfileDetailOut, ProfileIn, ProfileOut

router = APIRouter(tags=["profiles"])


@router.get("/interests")
def list_interests(db: Db) -> list[InterestOut]:
    return [InterestOut(slug=i.slug, name=i.name) for i in service.list_interests(db)]


@router.put("/profiles/me")
def save_my_profile(data: ProfileIn, user: VerifiedUser, db: Db) -> ProfileOut:
    return ProfileOut.from_model(service.save_profile(db, user, data))


@router.get("/profiles/{username}")
def get_profile(username: str, db: Db, session: OptionalSession) -> ProfileDetailOut:
    viewer = session.user if session else None
    profile = service.get_profile(db, username, viewer)
    return ProfileDetailOut(
        **ProfileOut.from_model(profile).model_dump(), **service.stats(db, profile, viewer)
    )


@router.get("/profiles/{username}/posts")
def profile_posts(
    username: str, db: Db, session: OptionalSession, cursor: str | None = None
) -> PostPage:
    viewer = session.user if session else None
    profile = service.get_profile(db, username, viewer)
    return posts.by_author(db, profile.user, viewer, cursor)
