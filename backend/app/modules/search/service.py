"""PostgreSQL full-text search (docs/ARCHITECTURE.md 8.6).

Posts, questions and resources match on stored tsvector columns with GIN indexes, ranked by
ts_rank. Every word is matched as a prefix, so results appear while someone is still
typing. People and communities are short text, so they match by substring. All
results respect blocks, removals and suspended accounts, exactly as the feeds do.
"""

import re

from sqlalchemy import func, literal_column, or_, select
from sqlalchemy.orm import Session

from app.core import pagination
from app.modules.communities import service as communities
from app.modules.communities.models import Community
from app.modules.follows.service import hidden_ids
from app.modules.posts import service as posts
from app.modules.posts.models import Post
from app.modules.profiles.models import Profile
from app.modules.questions import service as questions
from app.modules.questions.models import Question
from app.modules.resources import service as resources
from app.modules.resources.models import Resource
from app.modules.search.schemas import PersonOut, SearchOut
from app.modules.users.models import DELETED_ACCOUNT_ID, User

PREVIEW = 5  # per type, when searching everything
PAGE_SIZE = 20  # when searching one type
MAX_WORDS = 8


def prefix_query(q: str) -> str | None:
    """'entro law' -> 'entro:* & law:*'. Words are letters and digits only, so the
    result is always valid to_tsquery syntax."""
    words = re.findall(r"[^\W_]+", q.lower())[:MAX_WORDS]
    return " & ".join(f"{word}:*" for word in words) or None


def _like(q: str) -> str:
    escaped = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _ranked(db: Session, query, column, tsquery: str, offset: int, size: int) -> list:
    match = func.to_tsquery(literal_column("'english'"), tsquery)
    query = (
        query.where(column.op("@@")(match))
        .order_by(func.ts_rank(column, match).desc())
        .offset(offset)
        .limit(size + 1)
    )
    return list(db.scalars(query).unique())


def _people(db: Session, q: str, viewer: User | None, offset: int, size: int) -> list[Profile]:
    pattern = _like(q)
    query = (
        select(Profile)
        .join(User, User.id == Profile.user_id)
        .where(
            User.status == "active",
            User.id != DELETED_ACCOUNT_ID,
            or_(
                Profile.username.ilike(pattern),
                Profile.display_name.ilike(pattern),
                Profile.institution.ilike(pattern),
            ),
        )
    )
    if viewer is not None:
        query = query.where(Profile.user_id.not_in(hidden_ids(viewer.id)))
    # Exact and prefix username matches first.
    starts = Profile.username.ilike(pattern[1:])
    query = query.order_by(starts.desc(), Profile.username).offset(offset).limit(size + 1)
    return list(db.scalars(query).unique())


def _communities(db: Session, q: str, offset: int, size: int) -> list[Community]:
    pattern = _like(q)
    query = (
        select(Community)
        .where(or_(Community.name.ilike(pattern), Community.description.ilike(pattern)))
        .order_by(Community.member_count.desc(), Community.name)
        .offset(offset)
        .limit(size + 1)
    )
    return list(db.scalars(query))


def search(db: Session, viewer: User | None, q: str, kind: str, cursor: str | None) -> SearchOut:
    one = kind != "all"
    size = PAGE_SIZE if one else PREVIEW
    offset = pagination.decode_offset(cursor) if one else 0
    tsquery = prefix_query(q)
    found: dict[str, list] = {
        "posts": [],
        "questions": [],
        "people": [],
        "communities": [],
        "resources": [],
    }

    if tsquery and kind in ("all", "posts"):
        found["posts"] = _ranked(
            db, posts.visible_posts(viewer), Post.search, tsquery, offset, size
        )
    if tsquery and kind in ("all", "questions"):
        found["questions"] = _ranked(
            db, questions.visible_questions(viewer), Question.search, tsquery, offset, size
        )
    if tsquery and kind in ("all", "resources"):
        found["resources"] = _ranked(
            db, resources.visible_resources(viewer), Resource.search, tsquery, offset, size
        )
    if kind in ("all", "people"):
        found["people"] = _people(db, q, viewer, offset, size)
    if kind in ("all", "communities"):
        found["communities"] = _communities(db, q, offset, size)

    more = one and len(found[kind]) > size
    trimmed = {name: items[:size] for name, items in found.items()}
    return SearchOut(
        posts=posts.to_out(db, trimmed["posts"], viewer),
        questions=questions.to_out(db, trimmed["questions"], viewer),
        people=[
            PersonOut(
                username=p.username,
                display_name=p.display_name,
                institution=p.institution,
                bio=p.bio,
            )
            for p in trimmed["people"]
        ],
        communities=communities.to_out(db, trimmed["communities"], viewer),
        resources=resources.to_out(db, trimmed["resources"], viewer),
        next_cursor=pagination.encode_offset(offset + size) if more else None,
    )
