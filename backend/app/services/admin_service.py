from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.affiliate_click import AffiliateClick
from app.models.product import Product
from app.models.product_interaction import ProductInteraction
from app.models.user import User
from app.models.wishlist import WishlistItem
from app.schemas.admin import AdminStatsResponse, AdminUserListResponse, AdminUserResponse
from app.services.affiliate_service import get_affiliate_stats


class AdminUserNotFoundError(Exception):
    pass


class SelfDemotionError(Exception):
    pass


def get_admin_stats(db: Session) -> AdminStatsResponse:
    total_users = db.scalar(select(func.count()).select_from(User)) or 0
    total_products = db.scalar(select(func.count()).select_from(Product)) or 0
    active_products = (
        db.scalar(
            select(func.count()).select_from(Product).where(Product.is_active.is_(True))
        )
        or 0
    )
    total_interactions = (
        db.scalar(select(func.count()).select_from(ProductInteraction)) or 0
    )
    total_wishlist_items = (
        db.scalar(select(func.count()).select_from(WishlistItem)) or 0
    )
    affiliate_stats = get_affiliate_stats(db)

    return AdminStatsResponse(
        total_users=total_users,
        total_products=total_products,
        active_products=active_products,
        total_interactions=total_interactions,
        total_wishlist_items=total_wishlist_items,
        total_affiliate_clicks=affiliate_stats.total_clicks,
        affiliate_unique_users=affiliate_stats.unique_users,
        clicks_by_context=affiliate_stats.clicks_by_context,
    )


def list_users(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
) -> AdminUserListResponse:
    query = select(User)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            or_(User.email.ilike(pattern), User.full_name.ilike(pattern))
        )

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    users = db.scalars(
        query.order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return AdminUserListResponse(
        items=[
            AdminUserResponse(
                id=str(user.id),
                email=user.email,
                full_name=user.full_name,
                is_admin=user.is_admin,
                is_verified=user.is_verified,
                created_at=user.created_at.isoformat(),
            )
            for user in users
        ],
        page=page,
        page_size=page_size,
        total=total,
    )


def update_user_admin_status(
    db: Session,
    *,
    user_id,
    is_admin: bool,
    acting_admin: User,
) -> User:
    if acting_admin.id == user_id and not is_admin:
        raise SelfDemotionError()

    user = db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise AdminUserNotFoundError()

    user.is_admin = is_admin
    db.commit()
    db.refresh(user)
    return user
