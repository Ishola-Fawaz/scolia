import uuid
from typing import Literal

from fastapi import APIRouter, status

from app.core.rate_limit import limit
from app.modules.auth.dependencies import Db, Member, OptionalSession
from app.modules.communities import service as communities
from app.modules.questions import service
from app.modules.questions.schemas import (
    AcceptIn,
    AnswerIn,
    AnswerOut,
    QuestionDetail,
    QuestionIn,
    QuestionPage,
    VoteIn,
    VoteOut,
)

router = APIRouter(tags=["questions"])
HOUR = 3600


@router.get("/questions")
def list_questions(
    db: Db,
    session: OptionalSession,
    tab: Literal["newest", "unanswered", "top"] = "newest",
    community: str | None = None,
    cursor: str | None = None,
) -> QuestionPage:
    viewer = session.user if session else None
    found = communities.get(db, community) if community else None
    return service.list_questions(db, viewer, tab, found, cursor)


@router.post("/questions", status_code=status.HTTP_201_CREATED)
def ask(data: QuestionIn, user: Member, db: Db) -> QuestionDetail:
    limit(f"question:{user.id}", 30, HOUR)
    return service.detail(db, service.ask(db, user, data), user)


@router.get("/questions/{question_id}")
def get_question(question_id: uuid.UUID, db: Db, session: OptionalSession) -> QuestionDetail:
    viewer = session.user if session else None
    return service.detail(db, service.get_question(db, question_id, viewer), viewer)


@router.patch("/questions/{question_id}")
def edit_question(question_id: uuid.UUID, data: QuestionIn, user: Member, db: Db) -> QuestionDetail:
    question = service.edit_question(db, question_id, user, data.title, data.body)
    return service.detail(db, question, user)


@router.delete("/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(question_id: uuid.UUID, user: Member, db: Db) -> None:
    service.delete_question(db, question_id, user)


@router.post("/questions/{question_id}/answers", status_code=status.HTTP_201_CREATED)
def answer(question_id: uuid.UUID, data: AnswerIn, user: Member, db: Db) -> AnswerOut:
    limit(f"answer:{user.id}", 30, HOUR)
    created = service.answer(db, question_id, user, data.body)
    return service.own_answer_out(db, created, user)


@router.patch("/answers/{answer_id}")
def edit_answer(answer_id: uuid.UUID, data: AnswerIn, user: Member, db: Db) -> AnswerOut:
    found = service.edit_answer(db, answer_id, user, data.body)
    return service.own_answer_out(db, found, user)


@router.delete("/answers/{answer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_answer(answer_id: uuid.UUID, user: Member, db: Db) -> None:
    service.delete_answer(db, answer_id, user)


@router.put("/questions/{question_id}/vote")
def vote_question(question_id: uuid.UUID, data: VoteIn, user: Member, db: Db) -> VoteOut:
    limit(f"vote:{user.id}", 300, HOUR)
    return service.vote(db, "question", question_id, user, data.value)


@router.delete("/questions/{question_id}/vote")
def unvote_question(question_id: uuid.UUID, user: Member, db: Db) -> VoteOut:
    return service.unvote(db, "question", question_id, user)


@router.put("/answers/{answer_id}/vote")
def vote_answer(answer_id: uuid.UUID, data: VoteIn, user: Member, db: Db) -> VoteOut:
    limit(f"vote:{user.id}", 300, HOUR)
    return service.vote(db, "answer", answer_id, user, data.value)


@router.delete("/answers/{answer_id}/vote")
def unvote_answer(answer_id: uuid.UUID, user: Member, db: Db) -> VoteOut:
    return service.unvote(db, "answer", answer_id, user)


@router.put("/questions/{question_id}/accepted")
def accept(question_id: uuid.UUID, data: AcceptIn, user: Member, db: Db) -> QuestionDetail:
    return service.detail(db, service.accept(db, question_id, user, data.answer_id), user)


@router.delete("/questions/{question_id}/accepted")
def unaccept(question_id: uuid.UUID, user: Member, db: Db) -> QuestionDetail:
    return service.detail(db, service.unaccept(db, question_id, user), user)
