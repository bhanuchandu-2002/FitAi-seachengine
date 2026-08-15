from pydantic import BaseModel, Field


class AdminStatsResponse(BaseModel):
    total_users: int
    total_products: int
    active_products: int
    total_interactions: int
    total_wishlist_items: int
    total_affiliate_clicks: int
    affiliate_unique_users: int
    clicks_by_context: dict[str, int]


class AdminIngestionResponse(BaseModel):
    source: str
    created: int
    updated: int
    total: int


class AdminUserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    is_admin: bool
    is_verified: bool
    created_at: str


class AdminUserListResponse(BaseModel):
    items: list[AdminUserResponse]
    page: int
    page_size: int
    total: int


class AdminUserUpdate(BaseModel):
    is_admin: bool = Field(...)
