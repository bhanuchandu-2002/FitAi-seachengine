from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    title: str | None = Field(default=None, max_length=120)
    body: str = Field(min_length=10, max_length=2000)
    size_purchased: str | None = Field(default=None, max_length=20)
    fit_feedback: str | None = Field(default=None, max_length=30)


class ReviewAuthor(BaseModel):
    full_name: str

    model_config = {"from_attributes": True}


class ReviewResponse(BaseModel):
    id: UUID
    product_id: UUID
    rating: int
    title: str | None
    body: str
    size_purchased: str | None
    fit_feedback: str | None
    is_verified: bool
    helpful_count: int
    created_at: datetime
    author_name: str

    model_config = {"from_attributes": True}


class ReviewListResponse(BaseModel):
    items: list[ReviewResponse]
    total: int
    average_rating: float
    rating_breakdown: dict[str, int]
