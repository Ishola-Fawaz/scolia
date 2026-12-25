"""Imports every model, so SQLAlchemy relationships and Alembic see all tables."""

from app.core.rate_limit import RateLimitHit
from app.jobs.models import Job
from app.modules.bookmarks.models import Bookmark
from app.modules.communities.models import Community, CommunityMember
from app.modules.copyright.models import CopyrightNotice, CopyrightStrike, CounterNotice
from app.modules.files.models import BlockedFile, File
from app.modules.follows.models import Block, Follow
from app.modules.moderation.models import Appeal, ModerationAction, Report
from app.modules.notifications.models import Notification, NotificationPreference
from app.modules.posts.models import Comment, Post
from app.modules.profiles.models import Interest, Profile, profile_interests
from app.modules.questions.models import Answer, AnswerVote, Question, QuestionVote
from app.modules.reactions.models import Reaction
from app.modules.reputation.models import ReputationEvent, UserReputation
from app.modules.resources.models import Resource
from app.modules.users.models import AccountToken, AuthSession, PolicyAcceptance, User

__all__ = [
    "Answer",
    "AnswerVote",
    "Appeal",
    "BlockedFile",
    "CopyrightNotice",
    "CopyrightStrike",
    "CounterNotice",
    "File",
    "Resource",
    "Community",
    "CommunityMember",
    "Question",
    "QuestionVote",
    "ReputationEvent",
    "UserReputation",
    "AccountToken",
    "AuthSession",
    "Block",
    "Bookmark",
    "Comment",
    "Follow",
    "Interest",
    "Job",
    "ModerationAction",
    "Notification",
    "NotificationPreference",
    "PolicyAcceptance",
    "Post",
    "Profile",
    "RateLimitHit",
    "Reaction",
    "Report",
    "User",
    "profile_interests",
]
