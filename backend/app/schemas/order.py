from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CheckoutItemInput(BaseModel):
    product_id: UUID
    quantity: int = Field(ge=1, le=10)
    size: str | None = None


class CheckoutRequest(BaseModel):
    payment_method: str = Field(pattern="^(cod|upi|card)$")
    shipping_name: str = Field(min_length=2, max_length=120)
    shipping_phone: str = Field(min_length=10, max_length=20)
    shipping_address: str = Field(min_length=5, max_length=500)
    shipping_city: str = Field(min_length=2, max_length=80)
    shipping_state: str = Field(min_length=2, max_length=80)
    shipping_pincode: str = Field(min_length=6, max_length=6)


class OrderItemResponse(BaseModel):
    id: UUID
    product_id: UUID
    title: str
    image_url: str | None
    size: str | None
    quantity: int
    unit_price: float
    currency: str

    model_config = {"from_attributes": True}


class OrderResponse(BaseModel):
    id: UUID
    order_number: str
    status: str
    payment_method: str
    payment_status: str
    subtotal: float
    shipping_fee: float
    total: float
    currency: str
    shipping_name: str
    shipping_phone: str
    shipping_address: str
    shipping_city: str
    shipping_state: str
    shipping_pincode: str
    estimated_delivery: str | None
    created_at: datetime
    items: list[OrderItemResponse]

    model_config = {"from_attributes": True}


class OrderListResponse(BaseModel):
    items: list[OrderResponse]
    total: int
