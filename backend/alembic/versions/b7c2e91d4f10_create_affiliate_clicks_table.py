"""create affiliate_clicks table

Revision ID: b7c2e91d4f10
Revises: a3f451cc83fa
Create Date: 2026-08-08 21:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b7c2e91d4f10"
down_revision: Union[str, Sequence[str], None] = "a3f451cc83fa"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "affiliate_clicks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=True),
        sa.Column("product_id", sa.UUID(), nullable=False),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column(
            "click_context",
            sa.Enum(
                "recommendation",
                "catalog",
                "product_detail",
                name="affiliate_click_context_enum",
            ),
            nullable=False,
        ),
        sa.Column("destination_url", sa.String(length=500), nullable=False),
        sa.Column("session_id", sa.String(length=255), nullable=True),
        sa.Column("referrer", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_affiliate_clicks_click_context"),
        "affiliate_clicks",
        ["click_context"],
        unique=False,
    )
    op.create_index(
        op.f("ix_affiliate_clicks_created_at"),
        "affiliate_clicks",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_affiliate_clicks_product_id"),
        "affiliate_clicks",
        ["product_id"],
        unique=False,
    )
    op.create_index(
        "ix_affiliate_clicks_product_created_at",
        "affiliate_clicks",
        ["product_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_affiliate_clicks_source"),
        "affiliate_clicks",
        ["source"],
        unique=False,
    )
    op.create_index(
        op.f("ix_affiliate_clicks_user_id"),
        "affiliate_clicks",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_affiliate_clicks_user_created_at",
        "affiliate_clicks",
        ["user_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_affiliate_clicks_user_created_at", table_name="affiliate_clicks")
    op.drop_index(op.f("ix_affiliate_clicks_user_id"), table_name="affiliate_clicks")
    op.drop_index(op.f("ix_affiliate_clicks_source"), table_name="affiliate_clicks")
    op.drop_index("ix_affiliate_clicks_product_created_at", table_name="affiliate_clicks")
    op.drop_index(op.f("ix_affiliate_clicks_product_id"), table_name="affiliate_clicks")
    op.drop_index(op.f("ix_affiliate_clicks_created_at"), table_name="affiliate_clicks")
    op.drop_index(op.f("ix_affiliate_clicks_click_context"), table_name="affiliate_clicks")
    op.drop_table("affiliate_clicks")
    op.execute("DROP TYPE IF EXISTS affiliate_click_context_enum")
