from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.follows.models import Follow
from app.modules.follows.service import has_blocked, is_following
from app.modules.profiles.models import Interest, Profile
from app.modules.profiles.schemas import ProfileIn
from app.modules.reputation.service import total as reputation_total
from app.modules.users.models import DELETED_ACCOUNT_ID, User

USERNAME_TAKEN = AppError(
    409, "username_taken", "That username is taken.", {"username": "That username is taken."}
)


def list_interests(db: Session) -> list[Interest]:
    return list(db.scalars(select(Interest).order_by(Interest.name)))


def save_profile(db: Session, user: User, data: ProfileIn) -> Profile:
    """Create the profile during onboarding, or update it later."""
    slugs = set(data.interests)
    interests = list(db.scalars(select(Interest).where(Interest.slug.in_(slugs)))) if slugs else []
    if len(interests) != len(slugs):
        raise AppError(
            422,
            "validation_error",
            "Check the highlighted fields and try again.",
            {"interests": "Choose interests from the list."},
        )
    taken_by = db.scalar(select(Profile.user_id).where(Profile.username == data.username))
    if taken_by is not None and taken_by != user.id:
        raise USERNAME_TAKEN
    profile = user.profile
    if profile is None:
        profile = Profile(user_id=user.id)
        db.add(profile)
    profile.username = data.username
    profile.display_name = data.display_name
    profile.bio = data.bio
    profile.institution = data.institution
    profile.interests = interests
    try:
        db.commit()
    except IntegrityError as exc:  # Claimed at the same moment by someone else.
        db.rollback()
        raise USERNAME_TAKEN from exc
    db.refresh(profile)
    return profile


def get_profile(db: Session, username: str, viewer: User | None = None) -> Profile:
    """Someone who blocked the viewer looks the same as a missing account."""
    profile = db.scalar(select(Profile).where(Profile.username == username.lower()))
    if profile is None or profile.user.status != "active" or profile.user_id == DELETED_ACCOUNT_ID:
        raise AppError(404, "not_found", "That profile doesn't exist.")
    if viewer is not None and has_blocked(db, profile.user_id, viewer.id):
        raise AppError(404, "not_found", "That profile doesn't exist.")
    return profile


def stats(db: Session, profile: Profile, viewer: User | None) -> dict:
    count = lambda column: db.scalar(  # noqa: E731
        select(func.count()).select_from(Follow).where(column == profile.user_id)
    )
    viewer_state = None
    if viewer is not None and viewer.id != profile.user_id:
        viewer_state = {
            "following": is_following(db, viewer.id, profile.user_id),
            "blocked": has_blocked(db, viewer.id, profile.user_id),
        }
    return {
        "follower_count": count(Follow.followee_id),
        "following_count": count(Follow.follower_id),
        "reputation": reputation_total(db, profile.user_id),
        "viewer": viewer_state,
    }
