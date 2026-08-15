from datetime import datetime

from pydantic import BaseModel, Field


class SavedOutfitItem(BaseModel):
    external_id: str
    title: str
    price: float | None = None
    currency: str | None = None
    image_url: str | None = None
    product_url: str | None = None
    seller: str | None = None
    category: str
    query: str | None = None


class UserOutfitUpdate(BaseModel):
    items: list[SavedOutfitItem] = Field(default_factory=list)


class UserOutfitResponse(BaseModel):
    items: list[SavedOutfitItem]
    updated_at: datetime | None = None
