"""add brand size charts

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-08-11 11:35:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "brands",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("region", sa.String(length=20), nullable=False),
        sa.Column("fit_tendency", sa.String(length=20), nullable=False),
        sa.Column("origin_country", sa.String(length=80), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_brands_name", "brands", ["name"], unique=False)
    op.create_index("ix_brands_slug", "brands", ["slug"], unique=False)

    op.create_table(
        "brand_size_entries",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("brand_id", sa.UUID(), nullable=False),
        sa.Column("gender", sa.String(length=20), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("size_label", sa.String(length=20), nullable=False),
        sa.Column("chest_cm_min", sa.Numeric(5, 1), nullable=True),
        sa.Column("chest_cm_max", sa.Numeric(5, 1), nullable=True),
        sa.Column("waist_cm_min", sa.Numeric(5, 1), nullable=True),
        sa.Column("waist_cm_max", sa.Numeric(5, 1), nullable=True),
        sa.Column("hip_cm_min", sa.Numeric(5, 1), nullable=True),
        sa.Column("hip_cm_max", sa.Numeric(5, 1), nullable=True),
        sa.Column("inseam_cm_min", sa.Numeric(5, 1), nullable=True),
        sa.Column("inseam_cm_max", sa.Numeric(5, 1), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["brand_id"], ["brands.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_brand_size_entries_brand_id", "brand_size_entries", ["brand_id"], unique=False)
    op.create_index("ix_brand_size_entries_gender", "brand_size_entries", ["gender"], unique=False)
    op.create_index("ix_brand_size_entries_category", "brand_size_entries", ["category"], unique=False)
    op.create_index(
        "ix_brand_size_lookup",
        "brand_size_entries",
        ["brand_id", "gender", "category", "size_label"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_brand_size_lookup", table_name="brand_size_entries")
    op.drop_index("ix_brand_size_entries_category", table_name="brand_size_entries")
    op.drop_index("ix_brand_size_entries_gender", table_name="brand_size_entries")
    op.drop_index("ix_brand_size_entries_brand_id", table_name="brand_size_entries")
    op.drop_table("brand_size_entries")
    op.drop_index("ix_brands_slug", table_name="brands")
    op.drop_index("ix_brands_name", table_name="brands")
    op.drop_table("brands")
