import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from app.modules.communities.schemas import CommunityRef
from app.modules.posts.schemas import AuthorOut

TITLE_MIN, TITLE_MAX = 10, 200
BODY_MAX = 5000

Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=TITLE_MIN, max_length=TITLE_MAX)
]
Body = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=BODY_MAX)]


class QuestionIn(BaseModel):
    title: Title
    body: Body
    community: str | None = None  # slug; only when asking


class AnswerIn(BaseModel):
    body: Body


class VoteIn(BaseModel):
    value: Literal[1, -1]


class AcceptIn(BaseModel):
    answer_id: uuid.UUID


class ContentViewer(BaseModel):
    vote: int = 0  # 1, -1 or 0
    own: bool = False
    moderate: bool = False  # the viewer moderates its community, so can remove it


class QuestionOut(BaseModel):
    id: uuid.UUID
    title: str
    author: AuthorOut
    community: CommunityRef | None
    status: str
    body: str
    body_html: str
    score: int
    answer_count: int
    accepted_answer_id: uuid.UUID | None
    created_at: datetime
    edited_at: datetime | None
    viewer: ContentViewer


class QuestionPage(BaseModel):
    items: list[QuestionOut]
    next_cursor: str | None


class AnswerOut(BaseModel):
    id: uuid.UUID
    question_id: uuid.UUID
    author: AuthorOut | None  # hidden for removed, deleted and blocked answers
    status: str  # published, removed, deleted or hidden
    body: str
    body_html: str
    score: int
    accepted: bool
    created_at: datetime
    edited_at: datetime | None
    viewer: ContentViewer


class QuestionDetail(QuestionOut):
    answers: list[AnswerOut]


class VoteOut(BaseModel):
    score: int
    vote: int
