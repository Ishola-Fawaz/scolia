import re
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, StringConstraints

RESERVED = {"new", "create", "admin", "settings", "all", "mine"}


def _slug(value: str) -> str:
    value = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{1,38}[a-z0-9])", value) or "--" in value:
        raise ValueError(
            "Use 3–40 lowercase letters, numbers and single hyphens, starting and ending "
            "with a letter or number."
        )
    if value in RESERVED:
        raise ValueError("That address is reserved.")
    return value


Slug = Annotated[str, AfterValidator(_slug)]


class CommunityIn(BaseModel):
    slug: Slug
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=60)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""


class CommunityRef(BaseModel):
    slug: str
    name: str
    symbol: str


class CommunityViewer(BaseModel):
    member: bool = False
    role: str | None = None  # member or moderator


class CommunityOut(CommunityRef):
    description: str
    rules: str = ""
    member_count: int
    created_at: datetime
    viewer: CommunityViewer


class RulesIn(BaseModel):
    rules: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class ModeratorOut(BaseModel):
    username: str
    display_name: str | None
