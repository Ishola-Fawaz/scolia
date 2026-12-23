import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.modules.communities.schemas import CommunityRef

POST_MAX = 2000
COMMENT_MAX = 2000

PostBody = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=POST_MAX)
]
CommentBody = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=COMMENT_MAX)
]


class PostIn(BaseModel):
    body: PostBody
    community: str | None = None  # slug; only when creating


class CommentIn(BaseModel):
    body: CommentBody
    parent_id: uuid.UUID | None = None


class CommentEdit(BaseModel):
    body: CommentBody


class AuthorOut(BaseModel):
    username: str
    display_name: str | None
    # An erased account's: show "Deleted account", with no link to a profile.
    deleted: bool = False


class PostViewer(BaseModel):
    insightful: bool = False
    bookmarked: bool = False
    own: bool = False
    moderate: bool = False  # the viewer moderates its community, so can remove it


class PostOut(BaseModel):
    id: uuid.UUID
    author: AuthorOut
    community: CommunityRef | None = None
    status: str
    body: str  # empty unless published
    body_html: str
    created_at: datetime
    edited_at: datetime | None
    comment_count: int
    insightful_count: int
    viewer: PostViewer


class PostPage(BaseModel):
    items: list[PostOut]
    next_cursor: str | None


class CommentOut(BaseModel):
    id: uuid.UUID
    post_id: uuid.UUID
    parent_id: uuid.UUID | None
    depth: int
    author: AuthorOut | None  # hidden for removed, deleted and blocked replies
    status: str  # published, removed, deleted or hidden
    body: str
    body_html: str
    created_at: datetime
    edited_at: datetime | None
    own: bool
    moderate: bool = False


class ReactionOut(BaseModel):
    insightful: bool
    insightful_count: int
