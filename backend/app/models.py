"""Imports every model, so SQLAlchemy relationships and Alembic see all tables."""

from app.modules.bookmarks.models import Bookmark
from app.modules.follows.models import Block, Follow
from app.modules.moderation.models import ModerationAction, Report
from app.modules.posts.models import Comment, Post
from app.modules.profiles.models import Interest, Profile, profile_interests
from app.modules.reactions.models import Reaction
from app.modules.users.models import AccountToken, AuthSession, PolicyAcceptance, User

__all__ = [
    "AccountToken",
    "AuthSession",
    "Block",
    "Bookmark",
    "Comment",
    "Follow",
    "Interest",
    "ModerationAction",
    "PolicyAcceptance",
    "Post",
    "Profile",
    "Reaction",
    "Report",
    "User",
    "profile_interests",
]
