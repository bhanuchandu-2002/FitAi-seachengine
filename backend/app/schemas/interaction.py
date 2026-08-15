from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

InteractionTypeValue = Literal["view", "like", "dislike", "click", "wishlist"]


class ProductInteractionCreate(BaseModel):
    product_id: UUID
    interaction_type: InteractionTypeValue


class ProductInteractionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    interaction_type: InteractionTypeValue
    created_at: datetime


class ProductInteractionListResponse(BaseModel):
    items: list[ProductInteractionResponse]
