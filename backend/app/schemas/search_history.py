from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


SearchSource = Literal["catalog", "web"]


class SearchHistoryCreate(BaseModel):
    query: str = Field(min_length=1, max_length=255)
    source: SearchSource = "catalog"


class SearchHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    query: str
    source: SearchSource
    created_at: datetime


class SearchHistoryListResponse(BaseModel):
    items: list[SearchHistoryItem]
