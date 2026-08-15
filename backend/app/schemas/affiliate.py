from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.affiliate_click import AffiliateClickContext


class AffiliateClickCreate(BaseModel):
    click_context: AffiliateClickContext = AffiliateClickContext.product_detail
    session_id: str | None = Field(default=None, max_length=255)
    referrer: str | None = Field(default=None, max_length=500)


class AffiliateClickResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    click_id: UUID
    product_id: UUID
    source: str
    click_context: AffiliateClickContext
    destination_url: str


class TopProductClickStat(BaseModel):
    product_id: UUID
    title: str
    click_count: int


class AffiliateStatsResponse(BaseModel):
    total_clicks: int
    unique_users: int
    clicks_by_source: dict[str, int]
    clicks_by_context: dict[str, int]
    top_products: list[TopProductClickStat]


class AffiliateClickRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None
    product_id: UUID
    source: str
    click_context: AffiliateClickContext
    destination_url: str
    session_id: str | None
    referrer: str | None
    created_at: datetime
