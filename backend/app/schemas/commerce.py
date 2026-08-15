from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class PriceHistoryPoint(BaseModel):
    date: date
    price: float


class PriceHistoryResponse(BaseModel):
    store: str
    offer_key: str
    currency: str
    current_price: float
    lowest_price: float
    highest_price: float
    average_price: float
    price_dropped: bool
    drop_percent: float
    points: list[PriceHistoryPoint]
    days: int


class StoreCoupon(BaseModel):
    store: str
    code: str
    label: str
    description: str
    min_order: float | None = None
    expires_at: date | None = None


class CouponListResponse(BaseModel):
    items: list[StoreCoupon]
    total: int


class PriceAlertCreate(BaseModel):
    product_id: UUID | None = None
    store: str = Field(min_length=1, max_length=100)
    offer_key: str = Field(min_length=1, max_length=255)
    product_title: str = Field(min_length=1, max_length=255)
    product_url: str = Field(min_length=1, max_length=500)
    target_price: float = Field(gt=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)


class PriceAlertResponse(BaseModel):
    id: UUID
    product_id: UUID | None
    store: str
    offer_key: str
    product_title: str
    product_url: str
    target_price: float
    currency: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class PriceAlertListResponse(BaseModel):
    items: list[PriceAlertResponse]
    total: int


class PriceAlertCreateResponse(BaseModel):
    alert: PriceAlertResponse
    message: str
