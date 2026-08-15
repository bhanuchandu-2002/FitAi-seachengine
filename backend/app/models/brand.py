import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    region: Mapped[str] = mapped_column(String(20), nullable=False, default="GLOBAL")
    fit_tendency: Mapped[str] = mapped_column(
        String(20), nullable=False, default="true_to_size"
    )
    origin_country: Mapped[str | None] = mapped_column(String(80), nullable=True)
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

    size_entries: Mapped[list["BrandSizeEntry"]] = relationship(
        back_populates="brand",
        cascade="all, delete-orphan",
    )


class BrandSizeEntry(Base):
    __tablename__ = "brand_size_entries"
    __table_args__ = (
        Index(
            "ix_brand_size_lookup",
            "brand_id",
            "gender",
            "category",
            "size_label",
            unique=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    brand_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("brands.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    gender: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    size_label: Mapped[str] = mapped_column(String(20), nullable=False)
    chest_cm_min: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    chest_cm_max: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    waist_cm_min: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    waist_cm_max: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    hip_cm_min: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    hip_cm_max: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    shoulder_cm_min: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    shoulder_cm_max: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    inseam_cm_min: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    inseam_cm_max: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    brand: Mapped["Brand"] = relationship(back_populates="size_entries")
