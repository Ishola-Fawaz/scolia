"""Trust and safety: closing accounts, appeals, community rules and moderators' actions,
underage reports, and moderation notices.

Revision ID: 18e8e78d6bd0
Revises: 9c1815a09bb7
Create Date: 2026-12-23 15:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "18e8e78d6bd0"
down_revision = "9c1815a09bb7"
branch_labels = None
depends_on = None

KINDS = ("post_reply", "comment_reply", "answer", "answer_accepted", "follow")
NEW_KINDS = (*KINDS, "content_removed", "appeal_upheld", "appeal_overturned")
REASONS = ("spam", "harassment", "off_topic", "misinformation", "other")
NEW_REASONS = ("spam", "harassment", "off_topic", "misinformation", "underage", "other")


def _check(table: str, name: str, condition: str) -> None:
    op.drop_constraint(op.f(f"ck_{table}_{name}"), table, type_="check")
    op.create_check_constraint(op.f(f"ck_{table}_{name}"), table, condition)


def upgrade() -> None:
    # Accounts: closed while waiting to be erased.
    _check("users", "status", "status IN ('active', 'suspended', 'closed')")
    op.add_column("users", sa.Column("deletion_requested_at", sa.DateTime(timezone=True)))

    # Communities: rules, and the actions their own moderators take.
    op.add_column(
        "communities",
        sa.Column("rules", sa.String(length=2000), server_default="", nullable=False),
    )
    op.add_column("moderation_actions", sa.Column("community_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_moderation_actions_community_id_communities"),
        "moderation_actions",
        "communities",
        ["community_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # Reports: a suspected underage account.
    _check("reports", "reason", f"reason IN {NEW_REASONS}")

    # Appeals.
    op.create_table(
        "appeals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("action_id", sa.Uuid(), nullable=False),
        sa.Column("appellant_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.String(length=1000), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="open", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("decided_by_id", sa.Uuid(), nullable=True),
        sa.Column("decision_note", sa.String(length=500), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('open', 'upheld', 'overturned')", name=op.f("ck_appeals_status")
        ),
        sa.ForeignKeyConstraint(
            ["action_id"],
            ["moderation_actions.id"],
            name=op.f("fk_appeals_action_id_moderation_actions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["appellant_id"],
            ["users.id"],
            name=op.f("fk_appeals_appellant_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["decided_by_id"],
            ["users.id"],
            name=op.f("fk_appeals_decided_by_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_appeals")),
        sa.UniqueConstraint("action_id", name=op.f("uq_appeals_action_id")),
    )
    op.create_index("ix_appeals_status_created", "appeals", ["status", "created_at"])

    # Notifications: moderation notices, which name no one and point at the decision.
    _check("notifications", "kind", f"kind IN {NEW_KINDS}")
    op.alter_column("notifications", "actor_id", existing_type=sa.Uuid(), nullable=True)
    op.add_column("notifications", sa.Column("action_id", sa.Uuid(), nullable=True))
    op.create_index(op.f("ix_notifications_action_id"), "notifications", ["action_id"])
    op.create_foreign_key(
        op.f("fk_notifications_action_id_moderation_actions"),
        "notifications",
        "moderation_actions",
        ["action_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_notifications_action_id_moderation_actions"), "notifications", type_="foreignkey"
    )
    op.drop_index(op.f("ix_notifications_action_id"), table_name="notifications")
    op.drop_column("notifications", "action_id")
    op.execute("DELETE FROM notifications WHERE actor_id IS NULL")
    op.alter_column("notifications", "actor_id", existing_type=sa.Uuid(), nullable=False)
    _check("notifications", "kind", f"kind IN {KINDS}")
    op.drop_index("ix_appeals_status_created", table_name="appeals")
    op.drop_table("appeals")
    op.execute("UPDATE reports SET reason = 'other' WHERE reason = 'underage'")
    _check("reports", "reason", f"reason IN {REASONS}")
    op.drop_constraint(
        op.f("fk_moderation_actions_community_id_communities"),
        "moderation_actions",
        type_="foreignkey",
    )
    op.drop_column("moderation_actions", "community_id")
    op.drop_column("communities", "rules")
    op.drop_column("users", "deletion_requested_at")
    op.execute("UPDATE users SET status = 'suspended' WHERE status = 'closed'")
    _check("users", "status", "status IN ('active', 'suspended')")
