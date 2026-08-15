from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProfileBase(BaseModel):
    gender: str | None = None
    height_cm: float | None = Field(None, gt=0, le=300)
    weight_kg: float | None = Field(None, gt=0, le=500)
    body_type: str | None = None
    preferred_size: str | None = Field(None, max_length=20)
    preferred_styles: list[str] | None = None
    preferred_colors: list[str] | None = None
    preferred_brands: list[str] | None = None
    budget_min: float | None = Field(None, ge=0)
    budget_max: float | None = Field(None, ge=0)
    email_recommendations: bool | None = None
    email_marketing: bool | None = None
    email_price_alerts: bool | None = None

    @model_validator(mode="after")
    def validate_budget_range(self) -> "ProfileBase":
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_min > self.budget_max
        ):
            raise ValueError("budget_min must not exceed budget_max")
        return self


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(BaseModel):
    gender: str | None = None
    height_cm: float | None = Field(None, gt=0, le=300)
    weight_kg: float | None = Field(None, gt=0, le=500)
    body_type: str | None = None
    preferred_size: str | None = Field(None, max_length=20)
    preferred_styles: list[str] | None = None
    preferred_colors: list[str] | None = None
    preferred_brands: list[str] | None = None
    budget_min: float | None = Field(None, ge=0)
    budget_max: float | None = Field(None, ge=0)
    email_recommendations: bool | None = None
    email_marketing: bool | None = None
    email_price_alerts: bool | None = None

    @model_validator(mode="after")
    def validate_budget_range(self) -> "ProfileUpdate":
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_min > self.budget_max
        ):
            raise ValueError("budget_min must not exceed budget_max")
        return self


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    gender: str | None
    height_cm: float | None
    weight_kg: float | None
    body_type: str | None
    preferred_size: str | None
    preferred_styles: list[str] | None
    preferred_colors: list[str] | None
    preferred_brands: list[str] | None
    budget_min: float | None
    budget_max: float | None
    email_recommendations: bool
    email_marketing: bool
    email_price_alerts: bool
    shoulder_cm: float | None = None
    chest_cm: float | None = None
    waist_cm: float | None = None
    hip_cm: float | None = None
    body_front_photo_url: str | None = None
    body_back_photo_url: str | None = None
    body_statue_url: str | None = None
    body_scan_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
