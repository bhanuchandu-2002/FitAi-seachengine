from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class BehavioralPreferenceContext(BaseModel):
    liked_brands: list[str] = Field(default_factory=list)
    clicked_brands: list[str] = Field(default_factory=list)
    viewed_brands: list[str] = Field(default_factory=list)
    disliked_brands: list[str] = Field(default_factory=list)
    liked_categories: list[str] = Field(default_factory=list)
    clicked_categories: list[str] = Field(default_factory=list)
    viewed_categories: list[str] = Field(default_factory=list)
    disliked_categories: list[str] = Field(default_factory=list)


class UserPreferenceContext(BaseModel):
    gender: str | None = None
    body_type: str | None = None
    preferred_styles: list[str] = Field(default_factory=list)
    preferred_colors: list[str] = Field(default_factory=list)
    preferred_brands: list[str] = Field(default_factory=list)
    budget_min: float | None = None
    budget_max: float | None = None


class CandidateProductContext(BaseModel):
    product_id: UUID
    title: str
    brand: str | None = None
    category: str
    subcategory: str | None = None
    gender: str | None = None
    price: float
    currency: str
    rating: float | None = None
    score: float
    reasons: list[str] = Field(default_factory=list)


class AIAnalysisRequest(BaseModel):
    user_preferences: UserPreferenceContext
    behavioral_preferences: BehavioralPreferenceContext
    candidate_products: list[CandidateProductContext]


class AIProductInsight(BaseModel):
    product_id: UUID
    relevance_reason: str = Field(min_length=1, max_length=500)
    style_reason: str = Field(min_length=1, max_length=500)
    recommendation_note: str = Field(min_length=1, max_length=300)


class AIAnalysisResponse(BaseModel):
    insights: list[AIProductInsight]


class AIInsight(BaseModel):
    """Public-facing AI insight attached to a recommendation result."""

    relevance_reason: str
    style_reason: str
    recommendation_note: str

    model_config = ConfigDict(from_attributes=True)
