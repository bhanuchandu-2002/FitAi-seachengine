from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.product import Product
from app.models.user import User
from app.models.wishlist import WishlistItem
from app.services.product_service import ProductNotFoundError


class WishlistItemAlreadyExistsError(Exception):
    pass


class WishlistItemNotFoundError(Exception):
    pass


def add_to_wishlist(db: Session, user: User, product_id: UUID) -> WishlistItem:
    product = db.scalar(select(Product).where(Product.id == product_id))
    if product is None:
        raise ProductNotFoundError()

    existing = db.scalar(
        select(WishlistItem).where(
            WishlistItem.user_id == user.id,
            WishlistItem.product_id == product_id,
        )
    )
    if existing is not None:
        raise WishlistItemAlreadyExistsError()

    item = WishlistItem(user_id=user.id, product_id=product_id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def remove_from_wishlist(db: Session, user: User, product_id: UUID) -> None:
    item = db.scalar(
        select(WishlistItem).where(
            WishlistItem.user_id == user.id,
            WishlistItem.product_id == product_id,
        )
    )
    if item is None:
        raise WishlistItemNotFoundError()

    db.delete(item)
    db.commit()


def get_user_wishlist(
    db: Session,
    user: User,
    *,
    limit: int = 100,
) -> list[WishlistItem]:
    query = (
        select(WishlistItem)
        .options(joinedload(WishlistItem.product))
        .where(WishlistItem.user_id == user.id)
        .order_by(WishlistItem.created_at.desc())
        .limit(limit)
    )
    return list(db.scalars(query).unique().all())


def is_product_in_wishlist(db: Session, user: User, product_id: UUID) -> bool:
    item = db.scalar(
        select(WishlistItem).where(
            WishlistItem.user_id == user.id,
            WishlistItem.product_id == product_id,
        )
    )
    return item is not None


def get_wishlist_product_ids(db: Session, user: User) -> set[UUID]:
    rows = db.scalars(
        select(WishlistItem.product_id).where(WishlistItem.user_id == user.id)
    ).all()
    return set(rows)
