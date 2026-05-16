"""Add cases table and assignment case link

Revision ID: f1c2d3e4a5b6
Revises: db228213d86e
Create Date: 2026-05-14 12:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "f1c2d3e4a5b6"
down_revision: Union[str, None] = "db228213d86e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'casestatus') THEN
                CREATE TYPE casestatus AS ENUM ('open', 'closed', 'archived');
            END IF;
        END
        $$;
        """
    )

    case_status = postgresql.ENUM("open", "closed", "archived", name="casestatus", create_type=False)

    op.create_table(
        "cases",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("consultant_id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("status", case_status, nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["client_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["consultant_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_cases_id"), "cases", ["id"], unique=False)
    op.create_index(op.f("ix_cases_consultant_id"), "cases", ["consultant_id"], unique=False)
    op.create_index(op.f("ix_cases_client_id"), "cases", ["client_id"], unique=False)

    op.add_column("assignments", sa.Column("case_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_assignments_case_id_cases", "assignments", "cases", ["case_id"], ["id"])


def downgrade() -> None:
    op.drop_constraint("fk_assignments_case_id_cases", "assignments", type_="foreignkey")
    op.drop_column("assignments", "case_id")

    op.drop_index(op.f("ix_cases_client_id"), table_name="cases")
    op.drop_index(op.f("ix_cases_consultant_id"), table_name="cases")
    op.drop_index(op.f("ix_cases_id"), table_name="cases")
    op.drop_table("cases")

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_type WHERE typname = 'casestatus') THEN
                DROP TYPE casestatus;
            END IF;
        END
        $$;
        """
    )
