import uuid
from typing import Literal

from fastapi import APIRouter, status
from sqlalchemy import delete, update
from sqlalchemy.dialects.postgresql import insert

from app.core.rate_limit import limit
from app.modules.auth.dependencies import Db, Member, OptionalSession
from app.modules.bookmarks.models import Bookmark
from app.modules.posts import service
from app.modules.posts.models import Post
from app.modules.posts.schemas import (
    CommentEdit,
    CommentIn,
    CommentOut,
    PostIn,
    PostOut,
    PostPage,
    ReactionOut,
)
from app.modules.reactions.models import Reaction

router = APIRouter(tags=["posts"])
HOUR = 3600


def _viewer(session: OptionalSession):
    return session.user if session else None


@router.get("/feed")
def feed(
    db: Db,
    session: OptionalSession,
    tab: Literal["for_you", "following", "latest"] = "for_you",
    cursor: str | None = None,
) -> PostPage:
    viewer = _viewer(session)
    if tab == "latest":
        return service.latest(db, viewer, cursor)
    if tab == "following":
        if viewer is None:
            return PostPage(items=[], next_cursor=None)
        return service.following(db, viewer, cursor)
    return service.for_you(db, viewer, cursor)


@router.post("/posts", status_code=status.HTTP_201_CREATED)
def create_post(data: PostIn, user: Member, db: Db) -> PostOut:
    limit(f"post:{user.id}", 30, HOUR)
    return service.to_out(db, [service.create_post(db, user, data.body, data.community)], user)[0]


@router.get("/posts/{post_id}")
def get_post(post_id: uuid.UUID, db: Db, session: OptionalSession) -> PostOut:
    viewer = _viewer(session)
    return service.to_out(db, [service.get_post(db, post_id, viewer)], viewer)[0]


@router.patch("/posts/{post_id}")
def edit_post(post_id: uuid.UUID, data: PostIn, user: Member, db: Db) -> PostOut:
    return service.to_out(db, [service.edit_post(db, post_id, user, data.body)], user)[0]


@router.delete("/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(post_id: uuid.UUID, user: Member, db: Db) -> None:
    service.delete_post(db, post_id, user)


@router.get("/posts/{post_id}/comments")
def list_comments(post_id: uuid.UUID, db: Db, session: OptionalSession) -> list[CommentOut]:
    viewer = _viewer(session)
    return service.list_comments(db, service.get_post(db, post_id, viewer), viewer)


@router.post("/posts/{post_id}/comments", status_code=status.HTTP_201_CREATED)
def add_comment(post_id: uuid.UUID, data: CommentIn, user: Member, db: Db) -> CommentOut:
    limit(f"comment:{user.id}", 60, HOUR)
    comment = service.add_comment(db, post_id, user, data.body, data.parent_id)
    return service.comment_out(comment, user)


@router.patch("/comments/{comment_id}")
def edit_comment(comment_id: uuid.UUID, data: CommentEdit, user: Member, db: Db) -> CommentOut:
    return service.comment_out(service.edit_comment(db, comment_id, user, data.body), user)


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(comment_id: uuid.UUID, user: Member, db: Db) -> None:
    service.delete_comment(db, comment_id, user)


@router.put("/posts/{post_id}/reaction")
def react(post_id: uuid.UUID, user: Member, db: Db) -> ReactionOut:
    limit(f"react:{user.id}", 300, HOUR)
    post = service.interactive_post(db, post_id, user)
    added = db.execute(
        insert(Reaction)
        .values(post_id=post.id, user_id=user.id, kind="insightful")
        .on_conflict_do_nothing()
        .returning(Reaction.post_id)
    ).first()
    if added:
        db.execute(
            update(Post)
            .where(Post.id == post.id)
            .values(insightful_count=Post.insightful_count + 1)
        )
    db.commit()
    db.refresh(post)
    return ReactionOut(insightful=True, insightful_count=post.insightful_count)


@router.delete("/posts/{post_id}/reaction")
def unreact(post_id: uuid.UUID, user: Member, db: Db) -> ReactionOut:
    post = service.get_post(db, post_id, user)
    removed = db.execute(
        delete(Reaction)
        .where(Reaction.post_id == post.id, Reaction.user_id == user.id)
        .returning(Reaction.post_id)
    ).first()
    if removed:
        db.execute(
            update(Post)
            .where(Post.id == post.id)
            .values(insightful_count=Post.insightful_count - 1)
        )
    db.commit()
    db.refresh(post)
    return ReactionOut(insightful=False, insightful_count=post.insightful_count)


@router.put("/posts/{post_id}/bookmark", status_code=status.HTTP_204_NO_CONTENT)
def bookmark(post_id: uuid.UUID, user: Member, db: Db) -> None:
    post = service.interactive_post(db, post_id, user)
    db.execute(insert(Bookmark).values(user_id=user.id, post_id=post.id).on_conflict_do_nothing())
    db.commit()


@router.delete("/posts/{post_id}/bookmark", status_code=status.HTTP_204_NO_CONTENT)
def unbookmark(post_id: uuid.UUID, user: Member, db: Db) -> None:
    db.execute(delete(Bookmark).where(Bookmark.user_id == user.id, Bookmark.post_id == post_id))
    db.commit()


@router.get("/bookmarks")
def list_bookmarks(user: Member, db: Db, cursor: str | None = None) -> PostPage:
    return service.bookmarked(db, user, cursor)
