from uuid import UUID

from pydantic import BaseModel, Field


class SizeRecommendationResponse(BaseModel):
    product_id: UUID | None = None
    recommended_size: str
    confidence_score: float = Field(ge=0, le=100)
    explanation: str
    fit_notes: list[str] = Field(default_factory=list)
    brand_name: str | None = None
    brand_slug: str | None = None
    fit_label: str | None = None
    brand_fit_note: str | None = None
    used_brand_chart: bool = False
    is_personalized: bool = True
    user_measurements: dict[str, float | None] | None = None
    garment_measurements: dict[str, float | None] | None = None
    measurement_comparison: list[dict] = Field(default_factory=list)


class SizeEstimateRequest(BaseModel):
    brand: str | None = None
    category: str | None = None
    subcategory: str | None = None
    gender: str | None = None
    height_cm: float | None = Field(default=None, ge=120, le=230)
    weight_kg: float | None = Field(default=None, ge=30, le=200)
    body_type: str | None = None
