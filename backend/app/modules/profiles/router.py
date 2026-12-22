from fastapi import APIRouter

from app.modules.auth.dependencies import Db, VerifiedUser
from app.modules.profiles import service
from app.modules.profiles.schemas import InterestOut, ProfileIn, ProfileOut

router = APIRouter(tags=["profiles"])


@router.get("/interests")
def list_interests(db: Db) -> list[InterestOut]:
    return [InterestOut(slug=i.slug, name=i.name) for i in service.list_interests(db)]


@router.put("/profiles/me")
def save_my_profile(data: ProfileIn, user: VerifiedUser, db: Db) -> ProfileOut:
    return ProfileOut.from_model(service.save_profile(db, user, data))


@router.get("/profiles/{username}")
def get_profile(username: str, db: Db) -> ProfileOut:
    return ProfileOut.from_model(service.get_profile(db, username))
