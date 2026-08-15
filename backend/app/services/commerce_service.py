from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.price_alert import PriceAlert
from app.models.user import User
from app.schemas.commerce import StoreCoupon

STORE_COUPONS: list[StoreCoupon] = [
    StoreCoupon(
        store="Myntra",
        code="MYNTRA300",
        label="Flat ₹300 off",
        description="On fashion orders above ₹1,499",
        min_order=1499,
    ),
    StoreCoupon(
        store="Myntra",
        code="STYLE20",
        label="Extra 20% off",
        description="On selected styles",
        min_order=999,
    ),
    StoreCoupon(
        store="Flipkart",
        code="FKFASHION",
        label="10% off fashion",
        description="On apparel & footwear",
        min_order=799,
    ),
    StoreCoupon(
        store="Flipkart",
        code="BIGSAVE",
        label="Up to ₹500 off",
        description="Bank offer on select cards",
        min_order=1299,
    ),
    StoreCoupon(
        store="Ajio",
        code="AJIOFIRST",
        label="₹250 off first order",
        description="New users on fashion",
        min_order=999,
    ),
    StoreCoupon(
        store="Amazon Fashion",
        code="FASHION10",
        label="10% instant discount",
        description="On clothing & shoes",
        min_order=699,
    ),
    StoreCoupon(
        store="Nykaa Fashion",
        code="GLAM15",
        label="15% off",
        description="On fashion & accessories",
        min_order=1199,
    ),
    StoreCoupon(
        store="FitAI Catalog",
        code="FITAI100",
        label="₹100 welcome off",
        description="First FitAI catalog order",
        min_order=499,
    ),
]


def list_coupons(store: str | None = None) -> list[StoreCoupon]:
    if not store:
        return STORE_COUPONS
    normalized = store.strip().lower()
    return [coupon for coupon in STORE_COUPONS if coupon.store.lower() == normalized]


def get_best_coupon(store: str) -> StoreCoupon | None:
    coupons = list_coupons(store)
    return coupons[0] if coupons else None


class PriceAlertAlreadyExistsError(Exception):
    pass


class PriceAlertNotFoundError(Exception):
    pass


def create_price_alert(
    db: Session,
    user: User,
    *,
    product_id: UUID | None,
    store: str,
    offer_key: str,
    product_title: str,
    product_url: str,
    target_price: float,
    currency: str,
) -> PriceAlert:
    existing = db.scalar(
        select(PriceAlert).where(
            PriceAlert.user_id == user.id,
            PriceAlert.store == store,
            PriceAlert.offer_key == offer_key,
        ),
    )
    if existing is not None:
        raise PriceAlertAlreadyExistsError()

    alert = PriceAlert(
        user_id=user.id,
        product_id=product_id,
        store=store,
        offer_key=offer_key,
        product_title=product_title,
        product_url=product_url,
        target_price=target_price,
        currency=currency,
        is_active=True,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


def list_user_price_alerts(db: Session, user: User) -> list[PriceAlert]:
    return list(
        db.scalars(
            select(PriceAlert)
            .where(PriceAlert.user_id == user.id, PriceAlert.is_active.is_(True))
            .order_by(PriceAlert.created_at.desc()),
        ).all(),
    )


def delete_price_alert(db: Session, user: User, alert_id: UUID) -> None:
    alert = db.scalar(
        select(PriceAlert).where(
            PriceAlert.id == alert_id,
            PriceAlert.user_id == user.id,
        ),
    )
    if alert is None:
        raise PriceAlertNotFoundError()
    db.delete(alert)
    db.commit()
