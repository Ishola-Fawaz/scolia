"""Questions and answers (docs/ARCHITECTURE.md 8.5).

Votes and acceptance write reputation events in the same transaction, so a total can
never drift from what happened.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import Select, and_, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core import pagination
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.markdown import render
from app.modules.communities.models import Community
from app.modules.communities.service import for_posting, moderated_by
from app.modules.communities.service import ref as community_ref
from app.modules.follows.service import blocked_either_way, hidden_ids
from app.modules.notifications.service import notify
from app.modules.posts.service import author_out
from app.modules.questions.models import Answer, AnswerVote, Question, QuestionVote
from app.modules.questions.schemas import (
    AnswerOut,
    ContentViewer,
    QuestionDetail,
    QuestionIn,
    QuestionOut,
    QuestionPage,
    VoteOut,
)
from app.modules.reputation import service as reputation
from app.modules.users.models import User

PAGE_SIZE = 20
NOT_FOUND = AppError(404, "not_found", "This question doesn't exist or was deleted.")
ANSWER_NOT_FOUND = AppError(404, "not_found", "This answer doesn't exist or was deleted.")
VOTE_KINDS = {
    "question": ("question_upvoted", "question_downvoted"),
    "answer": ("answer_upvoted", "answer_downvoted"),
}


def _now() -> datetime:
    return datetime.now(UTC)


# Reading


def visible_questions(viewer: User | None) -> Select:
    query = (
        select(Question)
        .join(Question.author)
        .where(Question.status == "published", User.status == "active")
    )
    if viewer is not None:
        query = query.where(Question.author_id.not_in(hidden_ids(viewer.id)))
    return query


def _votes(db: Session, model, key, ids: list[uuid.UUID], viewer: User | None) -> dict:
    if viewer is None or not ids:
        return {}
    return dict(
        db.execute(select(key, model.value).where(model.user_id == viewer.id, key.in_(ids))).all()
    )


def to_out(db: Session, questions: list[Question], viewer: User | None) -> list[QuestionOut]:
    votes = _votes(db, QuestionVote, QuestionVote.question_id, [q.id for q in questions], viewer)
    moderated = moderated_by(db, viewer)
    out = []
    for q in questions:
        shown = q.status == "published"
        own = viewer is not None and q.author_id == viewer.id
        out.append(
            QuestionOut(
                id=q.id,
                title=q.title if shown else "",
                author=author_out(q.author),
                community=community_ref(q.community),
                status=q.status,
                body=q.body if shown else "",
                body_html=q.body_html if shown else "",
                score=q.score,
                answer_count=q.answer_count,
                accepted_answer_id=q.accepted_answer_id,
                created_at=q.created_at,
                edited_at=q.edited_at,
                viewer=ContentViewer(
                    vote=votes.get(q.id, 0),
                    own=own,
                    moderate=shown and not own and q.community_id in moderated,
                ),
            )
        )
    return out


def list_questions(
    db: Session,
    viewer: User | None,
    tab: str,
    community: Community | None,
    cursor: str | None,
) -> QuestionPage:
    query = visible_questions(viewer)
    if community is not None:
        query = query.where(Question.community_id == community.id)
    if tab == "top":
        # Ranked by score, so it pages by position instead of by time.
        offset = pagination.decode_offset(cursor)
        found = list(
            db.scalars(
                query.order_by(Question.score.desc(), Question.created_at.desc(), Question.id)
                .offset(offset)
                .limit(PAGE_SIZE + 1)
            ).unique()
        )
        more = len(found) > PAGE_SIZE
        found = found[:PAGE_SIZE]
        next_cursor = pagination.encode_offset(offset + PAGE_SIZE) if more else None
        return QuestionPage(items=to_out(db, found, viewer), next_cursor=next_cursor)
    if tab == "unanswered":
        query = query.where(Question.answer_count == 0)
    if cursor:
        when, last_id = pagination.decode(cursor)
        query = query.where(
            or_(
                Question.created_at < when,
                and_(Question.created_at == when, Question.id < last_id),
            )
        )
    found = list(
        db.scalars(
            query.order_by(Question.created_at.desc(), Question.id.desc()).limit(PAGE_SIZE + 1)
        ).unique()
    )
    more = len(found) > PAGE_SIZE
    found = found[:PAGE_SIZE]
    next_cursor = pagination.encode(found[-1].created_at, found[-1].id) if more else None
    return QuestionPage(items=to_out(db, found, viewer), next_cursor=next_cursor)


def get_question(db: Session, question_id: uuid.UUID, viewer: User | None) -> Question:
    """A removed question keeps its page, like a removed post."""
    question = db.get(Question, question_id)
    if question is None or question.status == "deleted" or question.author.status != "active":
        raise NOT_FOUND
    if viewer is not None and blocked_either_way(db, viewer.id, question.author_id):
        raise NOT_FOUND
    return question


def answers_out(db: Session, question: Question, viewer: User | None) -> list[AnswerOut]:
    answers = list(
        db.scalars(
            select(Answer)
            .where(Answer.question_id == question.id, Answer.status != "deleted")
            .order_by(Answer.score.desc(), Answer.created_at)
            .limit(500)
        ).unique()
    )
    hidden: set[uuid.UUID] = set()
    if viewer is not None:
        hidden = set(db.scalars(hidden_ids(viewer.id)))
    votes = _votes(db, AnswerVote, AnswerVote.answer_id, [a.id for a in answers], viewer)
    moderates = question.community_id in moderated_by(db, viewer)
    out = [
        answer_out(a, viewer, hidden, votes.get(a.id, 0), question, moderates=moderates)
        for a in answers
    ]
    # The accepted answer goes first, then the rest by score.
    out.sort(key=lambda a: not a.accepted)
    return out


def answer_out(
    answer: Answer,
    viewer: User | None,
    hidden: set[uuid.UUID],
    vote: int,
    question: Question,
    *,
    moderates: bool = False,
) -> AnswerOut:
    status = answer.status
    if status == "published" and (answer.author_id in hidden or answer.author.status != "active"):
        status = "hidden"
    shown = status == "published"
    return AnswerOut(
        id=answer.id,
        question_id=answer.question_id,
        author=author_out(answer.author) if shown else None,
        status=status,
        body=answer.body if shown else "",
        body_html=answer.body_html if shown else "",
        score=answer.score,
        accepted=question.accepted_answer_id == answer.id,
        created_at=answer.created_at,
        edited_at=answer.edited_at,
        viewer=ContentViewer(
            vote=vote if shown else 0,
            own=shown and viewer is not None and answer.author_id == viewer.id,
            moderate=shown and moderates and answer.author_id != viewer.id,
        ),
    )


def own_answer_out(db: Session, found: Answer, user: User) -> AnswerOut:
    question = db.get(Question, found.question_id)
    return answer_out(found, user, set(), 0, question)


def detail(db: Session, question: Question, viewer: User | None) -> QuestionDetail:
    base = to_out(db, [question], viewer)[0]
    answers = answers_out(db, question, viewer) if question.status == "published" else []
    return QuestionDetail(**base.model_dump(), answers=answers)


# Asking and answering


def _published_question(db: Session, question_id: uuid.UUID, user: User) -> Question:
    question = get_question(db, question_id, user)
    if question.status != "published":
        raise AppError(409, "not_available", "This question is closed to changes.")
    return question


def _own_question(db: Session, question_id: uuid.UUID, user: User) -> Question:
    question = _published_question(db, question_id, user)
    if question.author_id != user.id:
        raise AppError(403, "not_allowed", "You can only change your own questions.")
    return question


def ask(db: Session, user: User, data: QuestionIn) -> Question:
    joined = for_posting(db, user, data.community)
    question = Question(
        author_id=user.id,
        community_id=joined.id if joined else None,
        title=data.title,
        body=data.body,
        body_html=render(data.body),
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


def edit_question(
    db: Session, question_id: uuid.UUID, user: User, title: str, body: str
) -> Question:
    question = _own_question(db, question_id, user)
    question.title, question.body, question.body_html = title, body, render(body)
    question.edited_at = _now()
    db.commit()
    return question


def delete_question(db: Session, question_id: uuid.UUID, user: User) -> None:
    question = _own_question(db, question_id, user)
    if question.answer_count > 0:
        # Deleting would take away other people's answers and the reputation they earned.
        raise AppError(409, "has_answers", "Questions with answers can't be deleted.")
    reputation.revoke(db, "question", question.id)
    question.status, question.body, question.body_html = "deleted", "", ""
    db.commit()


def _count_answers(db: Session, question_id: uuid.UUID, change: int) -> None:
    db.execute(
        update(Question)
        .where(Question.id == question_id)
        .values(answer_count=Question.answer_count + change)
    )


def answer(db: Session, question_id: uuid.UUID, user: User, body: str) -> Answer:
    question = _published_question(db, question_id, user)
    created = Answer(question_id=question.id, author_id=user.id, body=body, body_html=render(body))
    db.add(created)
    _count_answers(db, question.id, 1)
    db.flush()
    notify(
        db,
        recipient_id=question.author_id,
        actor_id=user.id,
        kind="answer",
        question_id=question.id,
        answer_id=created.id,
    )
    db.commit()
    db.refresh(created)
    return created


def _own_answer(db: Session, answer_id: uuid.UUID, user: User) -> Answer:
    found = db.get(Answer, answer_id)
    if found is None or found.status != "published":
        raise ANSWER_NOT_FOUND
    if found.author_id != user.id:
        raise AppError(403, "not_allowed", "You can only change your own answers.")
    return found


def edit_answer(db: Session, answer_id: uuid.UUID, user: User, body: str) -> Answer:
    found = _own_answer(db, answer_id, user)
    found.body, found.body_html, found.edited_at = body, render(body), _now()
    db.commit()
    return found


def withdraw_answer(db: Session, found: Answer) -> None:
    """Shared by deletion and moderator removal: undo its count, acceptance and reputation."""
    reputation.revoke(db, "answer", found.id)
    db.execute(
        update(Question)
        .where(Question.id == found.question_id, Question.accepted_answer_id == found.id)
        .values(accepted_answer_id=None)
    )
    _count_answers(db, found.question_id, -1)


def delete_answer(db: Session, answer_id: uuid.UUID, user: User) -> None:
    found = _own_answer(db, answer_id, user)
    withdraw_answer(db, found)
    found.status, found.body, found.body_html = "deleted", "", ""
    db.commit()


# Voting and accepting


def _vote_target(db: Session, kind: str, target_id: uuid.UUID, user: User):
    if kind == "question":
        target = _published_question(db, target_id, user)
    else:
        target = db.get(Answer, target_id)
        if target is None or target.status != "published":
            raise ANSWER_NOT_FOUND
        _published_question(db, target.question_id, user)
        if blocked_either_way(db, user.id, target.author_id):
            raise ANSWER_NOT_FOUND
    if target.author_id == user.id:
        raise AppError(403, "own_content", "You can't vote on your own post.")
    return target


def _unvote(db: Session, kind: str, target, user: User) -> None:
    model, key = (
        (QuestionVote, QuestionVote.question_id)
        if kind == "question"
        else (AnswerVote, AnswerVote.answer_id)
    )
    old = db.execute(
        delete(model).where(key == target.id, model.user_id == user.id).returning(model.value)
    ).scalar()
    if old is not None:
        target.score -= old
        reputation.revoke(db, kind, target.id, kinds=VOTE_KINDS[kind], actor_id=user.id)


def reinstate(db: Session, target: Question | Answer) -> None:
    """Undo a removal's effects: its votes earn reputation again, and an answer counts again.

    An answer's acceptance isn't given back; the asker can accept it again.
    """
    kind = "question" if isinstance(target, Question) else "answer"
    model, key = (
        (QuestionVote, QuestionVote.question_id)
        if kind == "question"
        else (AnswerVote, AnswerVote.answer_id)
    )
    up, down = VOTE_KINDS[kind]
    for voter, value in db.execute(select(model.user_id, model.value).where(key == target.id)):
        reputation.award(db, target.author_id, up if value > 0 else down, kind, target.id, voter)
    if isinstance(target, Answer):
        _count_answers(db, target.question_id, 1)


def withdraw_votes(db: Session, user: User) -> None:
    """Take back every vote someone cast, as if they'd undone each (when erasing them)."""
    for kind, model, key, target_model in (
        ("question", QuestionVote, QuestionVote.question_id, Question),
        ("answer", AnswerVote, AnswerVote.answer_id, Answer),
    ):
        targets = db.scalars(
            select(target_model).join(model, key == target_model.id).where(model.user_id == user.id)
        ).unique()
        for target in list(targets):
            _unvote(db, kind, target, user)


def vote(db: Session, kind: str, target_id: uuid.UUID, user: User, value: int) -> VoteOut:
    target = _vote_target(db, kind, target_id, user)
    if value < 0 and not user.is_moderator:
        needed = get_settings().downvote_reputation
        if reputation.total(db, user.id) < needed:
            raise AppError(
                403, "not_enough_reputation", f"You need {needed} reputation to vote down."
            )
    _unvote(db, kind, target, user)
    model = QuestionVote if kind == "question" else AnswerVote
    values = {"question_id" if kind == "question" else "answer_id": target.id}
    db.execute(insert(model).values(user_id=user.id, value=value, **values))
    target.score += value
    up, down = VOTE_KINDS[kind]
    reputation.award(db, target.author_id, up if value > 0 else down, kind, target.id, user.id)
    db.commit()
    return VoteOut(score=target.score, vote=value)


def unvote(db: Session, kind: str, target_id: uuid.UUID, user: User) -> VoteOut:
    target = _vote_target(db, kind, target_id, user)
    _unvote(db, kind, target, user)
    db.commit()
    return VoteOut(score=target.score, vote=0)


def _clear_acceptance(db: Session, question: Question) -> None:
    if question.accepted_answer_id is not None:
        reputation.revoke(db, "answer", question.accepted_answer_id, kinds=("answer_accepted",))
        question.accepted_answer_id = None


def accept(db: Session, question_id: uuid.UUID, user: User, answer_id: uuid.UUID) -> Question:
    question = _own_question(db, question_id, user)
    found = db.get(Answer, answer_id)
    if found is None or found.question_id != question.id or found.status != "published":
        raise ANSWER_NOT_FOUND
    if question.accepted_answer_id == found.id:
        return question
    _clear_acceptance(db, question)
    question.accepted_answer_id = found.id
    if found.author_id != user.id:  # accepting your own answer earns nothing
        reputation.award(db, found.author_id, "answer_accepted", "answer", found.id, user.id)
        notify(
            db,
            recipient_id=found.author_id,
            actor_id=user.id,
            kind="answer_accepted",
            question_id=question.id,
            answer_id=found.id,
        )
    db.commit()
    return question


def unaccept(db: Session, question_id: uuid.UUID, user: User) -> Question:
    question = _own_question(db, question_id, user)
    _clear_acceptance(db, question)
    db.commit()
    return question


def count_for(db: Session, user: User) -> dict:
    """Questions and answers a member has posted, for their profile."""
    questions = db.scalar(
        select(func.count()).where(Question.author_id == user.id, Question.status == "published")
    )
    answers = db.scalar(
        select(func.count()).where(Answer.author_id == user.id, Answer.status == "published")
    )
    return {"question_count": questions or 0, "answer_count": answers or 0}
