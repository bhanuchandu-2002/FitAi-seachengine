from pydantic import BaseModel, Field, HttpUrl


class NormalizedProduct(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str | None = None
    brand: str | None = Field(None, max_length=100)
    category: str = Field(min_length=1, max_length=100)
    subcategory: str | None = Field(None, max_length=100)
    gender: str | None = Field(None, max_length=50)
    price: float = Field(ge=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    rating: float | None = Field(None, ge=0, le=5)
    review_count: int | None = Field(None, ge=0)
    image_url: HttpUrl | None = None
    product_url: HttpUrl
    affiliate_url: HttpUrl | None = None
    source: str = Field(min_length=1, max_length=100)
    source_product_id: str | None = Field(None, max_length=255)
    is_active: bool = True


class IngestionSummary(BaseModel):
    source: str
    received: int
    created: int
    updated: int
