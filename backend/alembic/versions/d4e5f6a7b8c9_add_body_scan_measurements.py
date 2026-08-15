"""add body scan measurements and shoulder chart fields

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-08-12
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("user_profiles", sa.Column("shoulder_cm", sa.Numeric(5, 1), nullable=True))
    op.add_column("user_profiles", sa.Column("chest_cm", sa.Numeric(5, 1), nullable=True))
    op.add_column("user_profiles", sa.Column("waist_cm", sa.Numeric(5, 1), nullable=True))
    op.add_column("user_profiles", sa.Column("hip_cm", sa.Numeric(5, 1), nullable=True))
    op.add_column("user_profiles", sa.Column("body_front_photo_url", sa.String(500), nullable=True))
    op.add_column("user_profiles", sa.Column("body_back_photo_url", sa.String(500), nullable=True))
    op.add_column("user_profiles", sa.Column("body_statue_url", sa.String(500), nullable=True))
    op.add_column(
        "user_profiles",
        sa.Column("body_scan_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.add_column(
        "brand_size_entries",
        sa.Column("shoulder_cm_min", sa.Numeric(5, 1), nullable=True),
    )
    op.add_column(
        "brand_size_entries",
        sa.Column("shoulder_cm_max", sa.Numeric(5, 1), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("brand_size_entries", "shoulder_cm_max")
    op.drop_column("brand_size_entries", "shoulder_cm_min")
    op.drop_column("user_profiles", "body_scan_at")
    op.drop_column("user_profiles", "body_statue_url")
    op.drop_column("user_profiles", "body_back_photo_url")
    op.drop_column("user_profiles", "body_front_photo_url")
    op.drop_column("user_profiles", "hip_cm")
    op.drop_column("user_profiles", "waist_cm")
    op.drop_column("user_profiles", "chest_cm")
    op.drop_column("user_profiles", "shoulder_cm")
