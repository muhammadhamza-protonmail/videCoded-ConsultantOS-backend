"""Add structured qualifications and profile location defaults

Revision ID: b2c3d4e5f6a7
Revises: a7b8c9d0e1f2
Create Date: 2026-05-16 13:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("qualifications", sa.JSON(), nullable=True))
    op.execute("UPDATE users SET country = 'Pakistan' WHERE country IS NULL OR country = ''")
    op.execute("UPDATE users SET city = 'Lahore' WHERE city IS NULL OR city = ''")
    op.execute("UPDATE users SET timezone = 'Asia/Karachi' WHERE timezone IS NULL OR timezone = ''")


def downgrade() -> None:
    op.drop_column("users", "qualifications")
