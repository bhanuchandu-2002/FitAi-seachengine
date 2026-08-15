from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.cart_item import CartItem
from app.models.product import Product
from app.models.user import User
from app.services.product_service import ProductNotFoundError


class CartItemNotFoundError(Exception):
    pass


def get_user_cart(db: Session, user: User) -> list[CartItem]:
    stmt = (
        select(CartItem)
        .options(joinedload(CartItem.product))
        .where(CartItem.user_id == user.id)
        .order_by(CartItem.updated_at.desc())
    )
    return list(db.scalars(stmt).all())


def add_to_cart(
    db: Session,
    user: User,
    product_id: UUID,
    *,
    quantity: int = 1,
    size: str | None = None,
) -> CartItem:
    product = db.scalar(select(Product).where(Product.id == product_id, Product.is_active.is_(True)))
    if product is None:
        raise ProductNotFoundError()

    existing = db.scalar(
        select(CartItem).where(
            CartItem.user_id == user.id,
            CartItem.product_id == product_id,
            CartItem.size == size,
        )
    )
    if existing is not None:
        existing.quantity = min(10, existing.quantity + quantity)
        db.commit()
        db.refresh(existing)
        return existing

    item = CartItem(user_id=user.id, product_id=product_id, quantity=quantity, size=size)
    db.add(item)
    db.commit()
    db.refresh(item)
    return db.scalar(
        select(CartItem).options(joinedload(CartItem.product)).where(CartItem.id == item.id)
    )


def update_cart_item(db: Session, user: User, item_id: UUID, *, quantity: int) -> CartItem:
    item = db.scalar(
        select(CartItem)
        .options(joinedload(CartItem.product))
        .where(CartItem.id == item_id, CartItem.user_id == user.id)
    )
    if item is None:
        raise CartItemNotFoundError()
    item.quantity = quantity
    db.commit()
    db.refresh(item)
    return item


def remove_cart_item(db: Session, user: User, item_id: UUID) -> None:
    item = db.scalar(select(CartItem).where(CartItem.id == item_id, CartItem.user_id == user.id))
    if item is None:
        raise CartItemNotFoundError()
    db.delete(item)
    db.commit()


def clear_cart(db: Session, user: User) -> None:
    items = get_user_cart(db, user)
    for item in items:
        db.delete(item)
    db.commit()
