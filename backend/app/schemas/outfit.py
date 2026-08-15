from pydantic import BaseModel, Field, field_validator


class OutfitItemInput(BaseModel):
    category: str | None = None
    color: str | None = None
    style: str | None = None


class OutfitRecommendationRequest(BaseModel):
    items: list[OutfitItemInput] = Field(min_length=1)
    occasion: str | None = None

    @field_validator("items")
    @classmethod
    def validate_items_not_empty(cls, value: list[OutfitItemInput]) -> list[OutfitItemInput]:
        if not value:
            raise ValueError("items must contain at least one clothing item")
        return value


class OutfitRecommendedProduct(BaseModel):
    external_id: str
    title: str
    price: float | None = None
    currency: str | None = None
    image_url: str | None = None
    product_url: str
    seller: str | None = None


class RecommendedSearchItem(BaseModel):
    query: str
    category: str
    products: list[OutfitRecommendedProduct] = Field(default_factory=list)


class OutfitRecommendationResponse(BaseModel):
    recommendation: str
    recommended_items: list[RecommendedSearchItem]
