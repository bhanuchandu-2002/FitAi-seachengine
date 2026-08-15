"""add email verification and notification preferences

Revision ID: f2a6c35d8e44
Revises: e1f5b24c7d33
Create Date: 2026-08-10 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f2a6c35d8e44"
down_revision: Union[str, Sequence[str], None] = "e1f5b24c7d33"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_verified",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.alter_column("users", "is_verified", server_default=None)

    op.add_column(
        "user_profiles",
        sa.Column(
            "email_recommendations",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.add_column(
        "user_profiles",
        sa.Column(
            "email_marketing",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "user_profiles",
        sa.Column(
            "email_price_alerts",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.alter_column("user_profiles", "email_recommendations", server_default=None)
    op.alter_column("user_profiles", "email_marketing", server_default=None)
    op.alter_column("user_profiles", "email_price_alerts", server_default=None)


def downgrade() -> None:
    op.drop_column("user_profiles", "email_price_alerts")
    op.drop_column("user_profiles", "email_marketing")
    op.drop_column("user_profiles", "email_recommendations")
    op.drop_column("users", "is_verified")
