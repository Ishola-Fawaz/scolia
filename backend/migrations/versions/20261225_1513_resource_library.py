"""The resource library: files and their checks, resources, copyright notices, counter-
notices and strikes, and a queue of its own for checking files.

Revision ID: 7f165b0f02df
Revises: 18e8e78d6bd0
Create Date: 2026-12-25 15:13:52
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "7f165b0f02df"
down_revision = "18e8e78d6bd0"
branch_labels = None
depends_on = None

OLD_TARGETS = ("post", "comment", "question", "answer", "user")
NEW_TARGETS = ("post", "comment", "question", "answer", "resource", "user")
OLD_KINDS = (
    "post_reply",
    "comment_reply",
    "answer",
    "answer_accepted",
    "follow",
    "content_removed",
    "appeal_upheld",
    "appeal_overturned",
)
NEW_KINDS = (*OLD_KINDS, "copyright_removed", "copyright_restored")


def _check(table: str, name: str, condition: str) -> None:
    op.drop_constraint(op.f(f"ck_{table}_{name}"), table, type_="check")
    op.create_check_constraint(op.f(f"ck_{table}_{name}"), table, condition)


def upgrade() -> None:
    op.create_table(
        "files",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("storage_key", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=True),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("size", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("problem", sa.String(length=32), nullable=True),
        sa.Column("virus_scanned", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("pages", sa.Integer(), nullable=True),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("excerpt", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('uploading', 'uploaded', 'checking', 'available', 'rejected', "
            "'quarantined')",
            name=op.f("ck_files_status"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"], name=op.f("fk_files_owner_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_files")),
        sa.UniqueConstraint("storage_key", name=op.f("uq_files_storage_key")),
    )
    op.create_index(op.f("ix_files_owner_id"), "files", ["owner_id"], unique=False)
    op.create_index(op.f("ix_files_sha256"), "files", ["sha256"], unique=False)
    op.create_index("ix_files_status_created", "files", ["status", "created_at"], unique=False)
    op.create_table(
        "resources",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=False),
        sa.Column("community_id", sa.Uuid(), nullable=True),
        sa.Column("file_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("body_html", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="published", nullable=False),
        sa.Column("download_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rights_confirmed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("edited_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "search",
            postgresql.TSVECTOR(),
            sa.Computed(
                "setweight(to_tsvector('english', title), 'A') || "
                "setweight(to_tsvector('english', body), 'B')",
                persisted=True,
            ),
            nullable=False,
        ),
        sa.CheckConstraint(
            "category IN ('notes', 'slides', 'past_questions', 'paper', 'dataset', 'other')",
            name=op.f("ck_resources_category"),
        ),
        sa.CheckConstraint(
            "status IN ('published', 'removed', 'deleted')", name=op.f("ck_resources_status")
        ),
        sa.ForeignKeyConstraint(
            ["author_id"],
            ["users.id"],
            name=op.f("fk_resources_author_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["community_id"],
            ["communities.id"],
            name=op.f("fk_resources_community_id_communities"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["file_id"], ["files.id"], name=op.f("fk_resources_file_id_files"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resources")),
        sa.UniqueConstraint("file_id", name=op.f("uq_resources_file_id")),
    )
    op.create_index(op.f("ix_resources_author_id"), "resources", ["author_id"], unique=False)
    op.create_index(op.f("ix_resources_community_id"), "resources", ["community_id"], unique=False)
    op.create_index("ix_resources_created", "resources", ["created_at", "id"], unique=False)
    op.create_index(
        "ix_resources_search", "resources", ["search"], unique=False, postgresql_using="gin"
    )
    op.create_table(
        "copyright_notices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=True),
        sa.Column("resource_title", sa.String(length=200), nullable=False),
        sa.Column("claimant_name", sa.String(length=200), nullable=False),
        sa.Column("claimant_email", sa.String(length=254), nullable=False),
        sa.Column("relationship", sa.String(length=16), nullable=False),
        sa.Column("work", sa.String(length=2000), nullable=False),
        sa.Column("signature", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="open", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("handled_by_id", sa.Uuid(), nullable=True),
        sa.Column("handled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("action_id", sa.Uuid(), nullable=True),
        sa.CheckConstraint(
            "relationship IN ('owner', 'agent')", name=op.f("ck_copyright_notices_relationship")
        ),
        sa.CheckConstraint(
            "status IN ('open', 'actioned', 'rejected', 'restored')",
            name=op.f("ck_copyright_notices_status"),
        ),
        sa.ForeignKeyConstraint(
            ["action_id"],
            ["moderation_actions.id"],
            name=op.f("fk_copyright_notices_action_id_moderation_actions"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["handled_by_id"],
            ["users.id"],
            name=op.f("fk_copyright_notices_handled_by_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["resource_id"],
            ["resources.id"],
            name=op.f("fk_copyright_notices_resource_id_resources"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_copyright_notices")),
    )
    op.create_index(
        op.f("ix_copyright_notices_action_id"), "copyright_notices", ["action_id"], unique=False
    )
    op.create_index(
        op.f("ix_copyright_notices_resource_id"), "copyright_notices", ["resource_id"], unique=False
    )
    op.create_index(
        "ix_copyright_notices_status_created",
        "copyright_notices",
        ["status", "created_at"],
        unique=False,
    )
    op.create_table(
        "blocked_files",
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("notice_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["notice_id"],
            ["copyright_notices.id"],
            name=op.f("fk_blocked_files_notice_id_copyright_notices"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("sha256", name=op.f("pk_blocked_files")),
    )
    op.create_index(
        op.f("ix_blocked_files_notice_id"), "blocked_files", ["notice_id"], unique=False
    )
    op.create_table(
        "copyright_strikes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("notice_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["notice_id"],
            ["copyright_notices.id"],
            name=op.f("fk_copyright_strikes_notice_id_copyright_notices"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_copyright_strikes_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_copyright_strikes")),
        sa.UniqueConstraint("notice_id", name=op.f("uq_copyright_strikes_notice_id")),
    )
    op.create_index(
        op.f("ix_copyright_strikes_user_id"), "copyright_strikes", ["user_id"], unique=False
    )
    op.create_table(
        "counter_notices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("notice_id", sa.Uuid(), nullable=False),
        sa.Column("uploader_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("contact", sa.String(length=500), nullable=False),
        sa.Column("statement", sa.String(length=2000), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["notice_id"],
            ["copyright_notices.id"],
            name=op.f("fk_counter_notices_notice_id_copyright_notices"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["uploader_id"],
            ["users.id"],
            name=op.f("fk_counter_notices_uploader_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_counter_notices")),
        sa.UniqueConstraint("notice_id", name=op.f("uq_counter_notices_notice_id")),
    )
    op.add_column(
        "jobs", sa.Column("queue", sa.String(length=16), server_default="default", nullable=False)
    )
    op.drop_index(op.f("ix_jobs_due"), table_name="jobs")
    op.create_index(
        "ix_jobs_due",
        "jobs",
        ["queue", "run_at"],
        unique=False,
        postgresql_where=sa.text("status = 'queued'"),
    )
    _check("reports", "target_type", f"target_type IN {NEW_TARGETS}")
    _check("notifications", "kind", f"kind IN {NEW_KINDS}")


def downgrade() -> None:
    op.execute(f"DELETE FROM notifications WHERE kind NOT IN {OLD_KINDS}")  # noqa: S608
    _check("notifications", "kind", f"kind IN {OLD_KINDS}")
    op.execute("DELETE FROM reports WHERE target_type = 'resource'")
    _check("reports", "target_type", f"target_type IN {OLD_TARGETS}")
    op.execute("DELETE FROM moderation_actions WHERE target_type = 'resource'")
    op.drop_index("ix_jobs_due", table_name="jobs", postgresql_where=sa.text("status = 'queued'"))
    op.create_index(
        op.f("ix_jobs_due"),
        "jobs",
        ["run_at"],
        unique=False,
        postgresql_where=sa.text("status = 'queued'"),
    )
    op.drop_column("jobs", "queue")
    op.drop_table("counter_notices")
    op.drop_index(op.f("ix_copyright_strikes_user_id"), table_name="copyright_strikes")
    op.drop_table("copyright_strikes")
    op.drop_index(op.f("ix_blocked_files_notice_id"), table_name="blocked_files")
    op.drop_table("blocked_files")
    op.drop_index("ix_copyright_notices_status_created", table_name="copyright_notices")
    op.drop_index(op.f("ix_copyright_notices_resource_id"), table_name="copyright_notices")
    op.drop_index(op.f("ix_copyright_notices_action_id"), table_name="copyright_notices")
    op.drop_table("copyright_notices")
    op.drop_index("ix_resources_search", table_name="resources", postgresql_using="gin")
    op.drop_index("ix_resources_created", table_name="resources")
    op.drop_index(op.f("ix_resources_community_id"), table_name="resources")
    op.drop_index(op.f("ix_resources_author_id"), table_name="resources")
    op.drop_table("resources")
    op.drop_index("ix_files_status_created", table_name="files")
    op.drop_index(op.f("ix_files_sha256"), table_name="files")
    op.drop_index(op.f("ix_files_owner_id"), table_name="files")
    op.drop_table("files")
