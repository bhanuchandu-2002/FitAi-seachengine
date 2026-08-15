from pydantic import BaseModel, Field

from app.schemas.ai import AIInsight
from app.schemas.product import ProductResponse


class ProductAlternative(BaseModel):
    product: ProductResponse
    score: float


class RecommendationResult(BaseModel):
    product: ProductResponse
    score: float
    reasons: list[str]
    ai_insight: AIInsight | None = None
    alternatives: list[ProductAlternative] = Field(default_factory=list)


class RecommendationListResponse(BaseModel):
    items: list[RecommendationResult]
