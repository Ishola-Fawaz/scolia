from fastapi import APIRouter, status

from app.modules.auth.dependencies import Db, Member
from app.modules.follows import service
from app.modules.profiles.service import get_profile

router = APIRouter(prefix="/profiles/{username}", tags=["follows"])


@router.post("/follow", status_code=status.HTTP_204_NO_CONTENT)
def follow(username: str, user: Member, db: Db) -> None:
    service.follow(db, user, get_profile(db, username, user).user)


@router.delete("/follow", status_code=status.HTTP_204_NO_CONTENT)
def unfollow(username: str, user: Member, db: Db) -> None:
    service.unfollow(db, user, get_profile(db, username, user).user)


@router.post("/block", status_code=status.HTTP_204_NO_CONTENT)
def block(username: str, user: Member, db: Db) -> None:
    service.block(db, user, get_profile(db, username, user).user)


@router.delete("/block", status_code=status.HTTP_204_NO_CONTENT)
def unblock(username: str, user: Member, db: Db) -> None:
    service.unblock(db, user, get_profile(db, username, user).user)
