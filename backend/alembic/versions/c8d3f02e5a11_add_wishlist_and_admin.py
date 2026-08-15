"""add wishlist table, is_admin, and wishlist interaction type

Revision ID: c8d3f02e5a11
Revises: b7c2e91d4f10
Create Date: 2026-08-10 14:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c8d3f02e5a11"
down_revision: Union[str, Sequence[str], None] = "b7c2e91d4f10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.execute("ALTER TYPE interaction_type_enum ADD VALUE IF NOT EXISTS 'wishlist'")

    op.create_table(
        "wishlist_items",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "product_id", name="uq_wishlist_user_product"),
    )
    op.create_index(
        op.f("ix_wishlist_items_product_id"),
        "wishlist_items",
        ["product_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_wishlist_items_user_id"),
        "wishlist_items",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_wishlist_items_user_id"), table_name="wishlist_items")
    op.drop_index(op.f("ix_wishlist_items_product_id"), table_name="wishlist_items")
    op.drop_table("wishlist_items")
    op.drop_column("users", "is_admin")
