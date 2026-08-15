from pydantic import BaseModel, Field, HttpUrl


MAX_SEARCH_QUERY_LENGTH = 200


class ProductSearchResult(BaseModel):
    external_id: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    brand: str | None = Field(None, max_length=100)
    category: str | None = Field(None, max_length=100)
    price: float | None = Field(None, ge=0)
    currency: str | None = Field(None, min_length=3, max_length=3)
    rating: float | None = Field(None, ge=0, le=5)
    review_count: int | None = Field(None, ge=0)
    image_url: HttpUrl | None = None
    product_url: HttpUrl
    seller: str | None = Field(None, max_length=100)
    source: str = Field(min_length=1, max_length=100)


class ProductSearchResponse(BaseModel):
    query: str
    provider: str
    items: list[ProductSearchResult]
    count: int
