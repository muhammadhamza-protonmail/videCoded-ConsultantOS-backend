"""reviews subscriptions audit and public flow

Revision ID: 9f3b2ab6d1c4
Revises: c7a62f2d8867
Create Date: 2026-04-30
"""

from alembic import op
import sqlalchemy as sa


revision = "9f3b2ab6d1c4"
down_revision = "c7a62f2d8867"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("form_templates", sa.Column("share_expires_at", sa.DateTime(), nullable=True))

    op.add_column("assignments", sa.Column("field_reviews", sa.JSON(), nullable=True))
    op.add_column("assignments", sa.Column("review_summary", sa.Text(), nullable=True))
    op.add_column("assignments", sa.Column("reviewed_at", sa.DateTime(), nullable=True))
    op.add_column("assignments", sa.Column("requires_changes", sa.Boolean(), nullable=True))
    op.execute("UPDATE assignments SET requires_changes = false WHERE requires_changes IS NULL")
    op.alter_column("assignments", "requires_changes", nullable=False)

    op.create_table(
        "consultant_subscriptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("consultant_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("client_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("consultant_id", "client_id", name="uq_consultant_client_subscription"),
    )

    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("token", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("is_used", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_password_reset_tokens_token", "password_reset_tokens", ["token"], unique=True)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("action", sa.String(length=120), nullable=False),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", sa.String(length=80), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"], unique=False)
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index("ix_password_reset_tokens_token", table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")

    op.drop_table("consultant_subscriptions")

    op.drop_column("assignments", "requires_changes")
    op.drop_column("assignments", "reviewed_at")
    op.drop_column("assignments", "review_summary")
    op.drop_column("assignments", "field_reviews")

    op.drop_column("form_templates", "share_expires_at")
