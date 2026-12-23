"""Posts and comments. Every read hides content from people the viewer blocked or was blocked by."""

import math
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, and_, or_, select, update
from sqlalchemy.orm import Session

from app.core import pagination
from app.core.exceptions import AppError
from app.core.markdown import render
from app.modules.bookmarks.models import Bookmark
from app.modules.communities.service import for_posting, moderated_by
from app.modules.communities.service import ref as community_ref
from app.modules.follows.models import Follow
from app.modules.follows.service import blocked_either_way, hidden_ids
from app.modules.notifications.service import notify
from app.modules.posts.models import Comment, Post
from app.modules.posts.schemas import AuthorOut, CommentOut, PostOut, PostPage, PostViewer
from app.modules.reactions.models import Reaction
from app.modules.users.models import DELETED_ACCOUNT_ID, User

PAGE_SIZE = 20
NOT_FOUND = AppError(404, "not_found", "This post doesn't exist or was deleted.")


def _now() -> datetime:
    return datetime.now(UTC)


def author_out(user: User) -> AuthorOut:
    if user.id == DELETED_ACCOUNT_ID:
        return AuthorOut(username=user.profile.username, display_name=None, deleted=True)
    return AuthorOut(username=user.profile.username, display_name=user.profile.display_name)


def visible_posts(viewer: User | None) -> Select:
    """Published posts by active members, minus anyone blocked either way."""
    query = (
        select(Post).join(Post.author).where(Post.status == "published", User.status == "active")
    )
    if viewer is not None:
        query = query.where(Post.author_id.not_in(hidden_ids(viewer.id)))
    return query


def to_out(db: Session, posts: list[Post], viewer: User | None) -> list[PostOut]:
    reacted: set[uuid.UUID] = set()
    saved: set[uuid.UUID] = set()
    ids = [p.id for p in posts]
    if viewer is not None and ids:
        reacted = set(
            db.scalars(
                select(Reaction.post_id).where(
                    Reaction.user_id == viewer.id, Reaction.post_id.in_(ids)
                )
            )
        )
        saved = set(
            db.scalars(
                select(Bookmark.post_id).where(
                    Bookmark.user_id == viewer.id, Bookmark.post_id.in_(ids)
                )
            )
        )
    moderated = moderated_by(db, viewer)
    out = []
    for post in posts:
        shown = post.status == "published"
        own = viewer is not None and post.author_id == viewer.id
        out.append(
            PostOut(
                id=post.id,
                author=author_out(post.author),
                community=community_ref(post.community),
                status=post.status,
                body=post.body if shown else "",
                body_html=post.body_html if shown else "",
                created_at=post.created_at,
                edited_at=post.edited_at,
                comment_count=post.comment_count,
                insightful_count=post.insightful_count,
                viewer=PostViewer(
                    insightful=post.id in reacted,
                    bookmarked=post.id in saved,
                    own=own,
                    moderate=shown and not own and post.community_id in moderated,
                ),
            )
        )
    return out


def page(db: Session, query: Select, cursor: str | None, viewer: User | None) -> PostPage:
    """Newest first, continuing after the cursor's post."""
    if cursor:
        when, last_id = pagination.decode(cursor)
        query = query.where(
            or_(Post.created_at < when, and_(Post.created_at == when, Post.id < last_id))
        )
    posts = list(
        db.scalars(
            query.order_by(Post.created_at.desc(), Post.id.desc()).limit(PAGE_SIZE + 1)
        ).unique()
    )
    more = len(posts) > PAGE_SIZE
    posts = posts[:PAGE_SIZE]
    next_cursor = pagination.encode(posts[-1].created_at, posts[-1].id) if more else None
    return PostPage(items=to_out(db, posts, viewer), next_cursor=next_cursor)


def latest(db: Session, viewer: User | None, cursor: str | None) -> PostPage:
    return page(db, visible_posts(viewer), cursor, viewer)


def following(db: Session, viewer: User, cursor: str | None) -> PostPage:
    followed = select(Follow.followee_id).where(Follow.follower_id == viewer.id)
    query = visible_posts(viewer).where(
        or_(Post.author_id.in_(followed), Post.author_id == viewer.id)
    )
    return page(db, query, cursor, viewer)


def by_author(db: Session, author: User, viewer: User | None, cursor: str | None) -> PostPage:
    return page(db, visible_posts(viewer).where(Post.author_id == author.id), cursor, viewer)


def for_you(db: Session, viewer: User | None, cursor: str | None) -> PostPage:
    """Transparent rule-based ranking (docs/ARCHITECTURE.md 8.2).

    Score = (1 + 2 x insightful + 1.5 x replies + 4 if you follow the author) / (hours + 2)^1.5,
    over the last 14 days. Each author gets at most 2 posts in a row of 10, so a few busy
    accounts can't fill the feed.
    """
    offset = pagination.decode_offset(cursor)
    candidates = list(
        db.scalars(
            visible_posts(viewer)
            .where(Post.created_at > _now() - timedelta(days=14))
            .order_by(Post.created_at.desc())
            .limit(500)
        ).unique()
    )
    followed: set[uuid.UUID] = set()
    if viewer is not None:
        followed = set(
            db.scalars(select(Follow.followee_id).where(Follow.follower_id == viewer.id))
        )

    def score(post: Post) -> float:
        hours = (_now() - post.created_at).total_seconds() / 3600
        boost = 4 if post.author_id in followed else 0
        engagement = 1 + 2 * post.insightful_count + 1.5 * post.comment_count + boost
        return engagement / math.pow(hours + 2, 1.5)

    ranked = sorted(candidates, key=score, reverse=True)
    ordered: list[Post] = []
    held: list[Post] = []
    for post in ranked:
        window = ordered[-9:]
        if sum(1 for p in window if p.author_id == post.author_id) >= 2:
            held.append(post)
        else:
            ordered.append(post)
    ordered.extend(held)
    page = ordered[offset : offset + PAGE_SIZE]
    more = offset + PAGE_SIZE < len(ordered)
    return PostPage(
        items=to_out(db, page, viewer),
        next_cursor=pagination.encode_offset(offset + PAGE_SIZE) if more else None,
    )


def bookmarked(db: Session, viewer: User, cursor: str | None) -> PostPage:
    query = visible_posts(viewer).join(
        Bookmark, and_(Bookmark.post_id == Post.id, Bookmark.user_id == viewer.id)
    )
    return page(db, query, cursor, viewer)


def get_post(db: Session, post_id: uuid.UUID, viewer: User | None) -> Post:
    """A removed post still has a page, so its replies keep their place."""
    post = db.get(Post, post_id)
    if post is None or post.status == "deleted" or post.author.status != "active":
        raise NOT_FOUND
    if viewer is not None and blocked_either_way(db, viewer.id, post.author_id):
        raise NOT_FOUND
    return post


def _own_published(db: Session, post_id: uuid.UUID, user: User) -> Post:
    post = get_post(db, post_id, user)
    if post.author_id != user.id:
        raise AppError(403, "not_allowed", "You can only change your own posts.")
    if post.status != "published":
        raise AppError(409, "not_editable", "This post can't be changed.")
    return post


def create_post(db: Session, user: User, body: str, community: str | None = None) -> Post:
    joined = for_posting(db, user, community)
    post = Post(
        author_id=user.id,
        community_id=joined.id if joined else None,
        body=body,
        body_html=render(body),
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


def edit_post(db: Session, post_id: uuid.UUID, user: User, body: str) -> Post:
    post = _own_published(db, post_id, user)
    post.body, post.body_html, post.edited_at = body, render(body), _now()
    db.commit()
    return post


def delete_post(db: Session, post_id: uuid.UUID, user: User) -> None:
    post = _own_published(db, post_id, user)
    post.status, post.body, post.body_html = "deleted", "", ""
    db.commit()


def interactive_post(db: Session, post_id: uuid.UUID, user: User) -> Post:
    """A post the user may reply to, react to or save."""
    post = get_post(db, post_id, user)
    if post.status != "published":
        raise AppError(409, "not_available", "You can't interact with this post.")
    return post


# Comments


def list_comments(db: Session, post: Post, viewer: User | None) -> list[CommentOut]:
    comments = list(
        db.scalars(
            select(Comment)
            .where(Comment.post_id == post.id)
            .order_by(Comment.created_at)
            .limit(1000)
        ).unique()
    )
    hidden: set[uuid.UUID] = set()
    if viewer is not None:
        hidden = set(db.scalars(hidden_ids(viewer.id)))
    moderates = post.community_id is not None and post.community_id in moderated_by(db, viewer)
    out = []
    for c in comments:
        status = c.status
        if status == "published" and (c.author_id in hidden or c.author.status != "active"):
            status = "hidden"
        shown = status == "published"
        out.append(
            CommentOut(
                id=c.id,
                post_id=c.post_id,
                parent_id=c.parent_id,
                depth=c.depth,
                author=author_out(c.author) if shown else None,
                status=status,
                body=c.body if shown else "",
                body_html=c.body_html if shown else "",
                created_at=c.created_at,
                edited_at=c.edited_at,
                own=shown and viewer is not None and c.author_id == viewer.id,
                moderate=shown and moderates and c.author_id != viewer.id,
            )
        )
    return out


def comment_out(comment: Comment, viewer: User) -> CommentOut:
    return CommentOut(
        id=comment.id,
        post_id=comment.post_id,
        parent_id=comment.parent_id,
        depth=comment.depth,
        author=author_out(comment.author),
        status=comment.status,
        body=comment.body,
        body_html=comment.body_html,
        created_at=comment.created_at,
        edited_at=comment.edited_at,
        own=comment.author_id == viewer.id,
    )


def _count_comments(db: Session, post_id: uuid.UUID, change: int) -> None:
    db.execute(
        update(Post).where(Post.id == post_id).values(comment_count=Post.comment_count + change)
    )


def add_comment(
    db: Session, post_id: uuid.UUID, user: User, body: str, parent_id: uuid.UUID | None
) -> Comment:
    post = interactive_post(db, post_id, user)
    depth = 0
    if parent_id is not None:
        parent = db.get(Comment, parent_id)
        if parent is None or parent.post_id != post.id or parent.status != "published":
            raise AppError(404, "not_found", "The reply you're answering no longer exists.")
        if blocked_either_way(db, user.id, parent.author_id):
            raise AppError(403, "not_allowed", "You can't reply to this person.")
        if parent.depth >= 2:
            raise AppError(422, "too_deep", "Replies can only go three levels deep.")
        depth = parent.depth + 1
    comment = Comment(
        post_id=post.id,
        author_id=user.id,
        parent_id=parent_id,
        depth=depth,
        body=body,
        body_html=render(body),
    )
    db.add(comment)
    _count_comments(db, post.id, 1)
    db.flush()
    if parent_id is None:
        notify(
            db,
            recipient_id=post.author_id,
            actor_id=user.id,
            kind="post_reply",
            post_id=post.id,
            comment_id=comment.id,
        )
    else:
        notify(
            db,
            recipient_id=parent.author_id,
            actor_id=user.id,
            kind="comment_reply",
            post_id=post.id,
            comment_id=comment.id,
        )
    db.commit()
    db.refresh(comment)
    return comment


def _own_comment(db: Session, comment_id: uuid.UUID, user: User) -> Comment:
    comment = db.get(Comment, comment_id)
    if comment is None or comment.status != "published":
        raise AppError(404, "not_found", "This reply doesn't exist or was deleted.")
    if comment.author_id != user.id:
        raise AppError(403, "not_allowed", "You can only change your own replies.")
    return comment


def edit_comment(db: Session, comment_id: uuid.UUID, user: User, body: str) -> Comment:
    comment = _own_comment(db, comment_id, user)
    comment.body, comment.body_html, comment.edited_at = body, render(body), _now()
    db.commit()
    return comment


def delete_comment(db: Session, comment_id: uuid.UUID, user: User) -> None:
    """Kept as a placeholder, so replies to it stay in place."""
    comment = _own_comment(db, comment_id, user)
    comment.status, comment.body, comment.body_html = "deleted", "", ""
    _count_comments(db, comment.post_id, -1)
    db.commit()
