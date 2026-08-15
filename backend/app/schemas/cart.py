from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.product import ProductResponse


class CartItemCreate(BaseModel):
    product_id: UUID
    quantity: int = Field(default=1, ge=1, le=10)
    size: str | None = Field(default=None, max_length=20)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=10)


class CartItemResponse(BaseModel):
    id: UUID
    product_id: UUID
    quantity: int
    size: str | None
    created_at: datetime
    updated_at: datetime
    product: ProductResponse

    model_config = {"from_attributes": True}


class CartResponse(BaseModel):
    items: list[CartItemResponse]
    item_count: int
    subtotal: float
    currency: str
