import secrets
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.cart_item import CartItem
from app.models.order import Order, OrderItem
from app.models.user import User
from app.services.cart_service import clear_cart, get_user_cart
from app.services.delivery_service import check_pincode_delivery


def _generate_order_number() -> str:
    return f"FIT{secrets.token_hex(4).upper()}"


def create_order_from_cart(
    db: Session,
    user: User,
    *,
    payment_method: str,
    shipping_name: str,
    shipping_phone: str,
    shipping_address: str,
    shipping_city: str,
    shipping_state: str,
    shipping_pincode: str,
) -> Order:
    cart_items = get_user_cart(db, user)
    if not cart_items:
        raise ValueError("Cart is empty")

    subtotal = sum(float(item.product.price) * item.quantity for item in cart_items)
    delivery = check_pincode_delivery(shipping_pincode, subtotal)
    if not delivery.serviceable:
        raise ValueError(delivery.message)

    shipping_fee = delivery.shipping_fee
    total = subtotal + shipping_fee
    estimated_delivery = (
        f"{delivery.standard_days_min}-{delivery.standard_days_max} business days"
    )

    order = Order(
        user_id=user.id,
        order_number=_generate_order_number(),
        status="confirmed",
        payment_method=payment_method,
        payment_status="paid" if payment_method in {"upi", "card"} else "cod_pending",
        subtotal=subtotal,
        shipping_fee=shipping_fee,
        total=total,
        currency="INR",
        shipping_name=shipping_name,
        shipping_phone=shipping_phone,
        shipping_address=shipping_address,
        shipping_city=shipping_city,
        shipping_state=shipping_state,
        shipping_pincode=shipping_pincode,
        estimated_delivery=estimated_delivery,
    )
    db.add(order)
    db.flush()

    for cart_item in cart_items:
        product = cart_item.product
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                title=product.title,
                image_url=product.image_url,
                size=cart_item.size,
                quantity=cart_item.quantity,
                unit_price=float(product.price),
                currency=product.currency,
                product_snapshot={"brand": product.brand, "category": product.category},
            )
        )

    clear_cart(db, user)
    db.commit()
    return db.scalar(
        select(Order).options(joinedload(Order.items)).where(Order.id == order.id)
    )


def list_user_orders(db: Session, user: User, *, limit: int = 20) -> list[Order]:
    stmt = (
        select(Order)
        .options(joinedload(Order.items))
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).unique().all())


def get_user_order(db: Session, user: User, order_id: UUID) -> Order | None:
    return db.scalar(
        select(Order)
        .options(joinedload(Order.items))
        .where(Order.id == order_id, Order.user_id == user.id)
    )
