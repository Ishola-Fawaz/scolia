import re
from datetime import datetime
from typing import TYPE_CHECKING, Annotated

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

if TYPE_CHECKING:
    from app.modules.profiles.models import Profile

RESERVED = {
    "about", "admin", "api", "help", "home", "me", "moderator", "moderators", "new",
    "null", "official", "root", "scolia", "settings", "staff", "support", "system", "team",
}  # fmt: skip
_USERNAME = re.compile(r"^[a-z0-9_]{3,30}$")


def _username(value: str) -> str:
    value = value.strip().lower()
    if not _USERNAME.match(value):
        raise ValueError("Use 3 to 30 letters, numbers or underscores.")
    if value in RESERVED:
        raise ValueError("That username isn't available.")
    return value


def _blank_to_none(value: str | None) -> str | None:
    return value or None


Username = Annotated[str, AfterValidator(_username)]


def _optional_text(max_length: int):
    return Annotated[
        str | None,
        StringConstraints(strip_whitespace=True, max_length=max_length),
        AfterValidator(_blank_to_none),
    ]


class InterestOut(BaseModel):
    slug: str
    name: str


class ProfileIn(BaseModel):
    username: Username
    display_name: _optional_text(50) = None
    bio: _optional_text(300) = None
    institution: _optional_text(120) = None
    interests: list[str] = Field(default_factory=list, max_length=10)


class ProfileViewer(BaseModel):
    following: bool
    blocked: bool


class ProfileOut(BaseModel):
    """Public fields only: safe to show anyone."""

    username: str
    display_name: str | None
    bio: str | None
    institution: str | None
    interests: list[InterestOut]
    joined_at: datetime

    @classmethod
    def from_model(cls, profile: "Profile") -> "ProfileOut":
        return cls(
            username=profile.username,
            display_name=profile.display_name,
            bio=profile.bio,
            institution=profile.institution,
            interests=[InterestOut(slug=i.slug, name=i.name) for i in profile.interests],
            joined_at=profile.created_at,
        )


class ProfileDetailOut(ProfileOut):
    follower_count: int
    following_count: int
    reputation: int = 0
    viewer: ProfileViewer | None  # None when signed out or viewing yourself
