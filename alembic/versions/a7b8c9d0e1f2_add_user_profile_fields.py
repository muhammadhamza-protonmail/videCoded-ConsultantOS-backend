"""Add user profile fields

Revision ID: a7b8c9d0e1f2
Revises: f1c2d3e4a5b6
Create Date: 2026-05-16 12:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, None] = "f1c2d3e4a5b6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("display_name", sa.String(length=120), nullable=True))
    op.add_column("users", sa.Column("first_name", sa.String(length=80), nullable=True))
    op.add_column("users", sa.Column("last_name", sa.String(length=80), nullable=True))
    op.add_column("users", sa.Column("phone_number", sa.String(length=40), nullable=True))
    op.add_column("users", sa.Column("country", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("city", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("timezone", sa.String(length=80), nullable=True))
    op.add_column("users", sa.Column("bio", sa.String(length=300), nullable=True))
    op.add_column("users", sa.Column("qualification", sa.String(length=180), nullable=True))
    op.add_column("users", sa.Column("experience_years", sa.Integer(), nullable=True))
    op.add_column("users", sa.Column("profile_image_path", sa.String(length=500), nullable=True))
    op.add_column("users", sa.Column("identity_keywords", sa.JSON(), nullable=True))
    op.add_column("users", sa.Column("audience_keywords", sa.JSON(), nullable=True))
    op.execute("UPDATE users SET display_name = username WHERE display_name IS NULL")
    op.execute("UPDATE users SET first_name = username WHERE first_name IS NULL")


def downgrade() -> None:
    op.drop_column("users", "audience_keywords")
    op.drop_column("users", "identity_keywords")
    op.drop_column("users", "profile_image_path")
    op.drop_column("users", "experience_years")
    op.drop_column("users", "qualification")
    op.drop_column("users", "bio")
    op.drop_column("users", "timezone")
    op.drop_column("users", "city")
    op.drop_column("users", "country")
    op.drop_column("users", "phone_number")
    op.drop_column("users", "last_name")
    op.drop_column("users", "first_name")
    op.drop_column("users", "display_name")
