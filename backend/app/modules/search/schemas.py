from pydantic import BaseModel

from app.modules.communities.schemas import CommunityOut
from app.modules.posts.schemas import PostOut
from app.modules.questions.schemas import QuestionOut
from app.modules.resources.schemas import ResourceOut


class PersonOut(BaseModel):
    username: str
    display_name: str | None
    institution: str | None
    bio: str | None


class SearchOut(BaseModel):
    posts: list[PostOut]
    questions: list[QuestionOut]
    people: list[PersonOut]
    communities: list[CommunityOut]
    resources: list[ResourceOut] = []
    next_cursor: str | None  # only when searching one type
