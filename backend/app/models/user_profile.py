import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    gender: Mapped[str | None] = mapped_column(String(50), nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    body_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    preferred_size: Mapped[str | None] = mapped_column(String(20), nullable=True)
    shoulder_cm: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    chest_cm: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    waist_cm: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    hip_cm: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    body_front_photo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    body_back_photo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    body_statue_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    body_scan_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    preferred_styles: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    preferred_colors: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    preferred_brands: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    budget_min: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    budget_max: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    email_recommendations: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    email_marketing: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    email_price_alerts: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(
        back_populates="profile",
        uselist=False,
    )
