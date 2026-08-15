from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

SortBy = Literal["price_asc", "price_desc", "rating_desc", "newest"]


class ProductBase(BaseModel):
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


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    title: str | None = Field(None, min_length=2, max_length=255)
    description: str | None = None
    brand: str | None = Field(None, max_length=100)
    category: str | None = Field(None, min_length=1, max_length=100)
    subcategory: str | None = Field(None, max_length=100)
    gender: str | None = Field(None, max_length=50)
    price: float | None = Field(None, ge=0)
    currency: str | None = Field(None, min_length=3, max_length=3)
    rating: float | None = Field(None, ge=0, le=5)
    review_count: int | None = Field(None, ge=0)
    image_url: HttpUrl | None = None
    product_url: HttpUrl | None = None
    affiliate_url: HttpUrl | None = None
    source: str | None = Field(None, min_length=1, max_length=100)
    source_product_id: str | None = Field(None, max_length=255)
    is_active: bool | None = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    brand: str | None
    category: str
    subcategory: str | None
    gender: str | None
    price: float
    currency: str
    rating: float | None
    review_count: int | None
    image_url: str | None
    product_url: str
    affiliate_url: str | None
    source: str
    source_product_id: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    page: int
    page_size: int
    total: int
