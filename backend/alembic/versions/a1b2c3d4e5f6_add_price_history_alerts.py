"""add price history snapshots and price alerts

Revision ID: a1b2c3d4e5f6
Revises: f2a6c35d8e44
Create Date: 2026-08-11 08:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "f2a6c35d8e44"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "product_price_snapshots",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=True),
        sa.Column("store", sa.String(length=100), nullable=False),
        sa.Column("offer_key", sa.String(length=255), nullable=False),
        sa.Column("price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_product_price_snapshots_product_id"),
        "product_price_snapshots",
        ["product_id"],
        unique=False,
    )
    op.create_index(
        "ix_price_snapshots_product_recorded",
        "product_price_snapshots",
        ["product_id", "recorded_at"],
        unique=False,
    )
    op.create_index(
        "ix_price_snapshots_store_offer_recorded",
        "product_price_snapshots",
        ["store", "offer_key", "recorded_at"],
        unique=False,
    )

    op.create_table(
        "price_alerts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=True),
        sa.Column("store", sa.String(length=100), nullable=False),
        sa.Column("offer_key", sa.String(length=255), nullable=False),
        sa.Column("product_title", sa.String(length=255), nullable=False),
        sa.Column("product_url", sa.String(length=500), nullable=False),
        sa.Column("target_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_notified_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "store", "offer_key", name="uq_price_alert_user_store_offer"),
    )
    op.create_index(
        op.f("ix_price_alerts_user_id"),
        "price_alerts",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_price_alerts_user_id"), table_name="price_alerts")
    op.drop_table("price_alerts")
    op.drop_index("ix_price_snapshots_store_offer_recorded", table_name="product_price_snapshots")
    op.drop_index("ix_price_snapshots_product_recorded", table_name="product_price_snapshots")
    op.drop_index(
        op.f("ix_product_price_snapshots_product_id"),
        table_name="product_price_snapshots",
    )
    op.drop_table("product_price_snapshots")
