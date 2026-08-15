from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.product import ProductResponse


class WishlistItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    created_at: datetime


class WishlistItemWithProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    created_at: datetime
    product: ProductResponse


class WishlistListResponse(BaseModel):
    items: list[WishlistItemWithProductResponse]
    total: int


class WishlistStatusResponse(BaseModel):
    product_id: UUID
    in_wishlist: bool
