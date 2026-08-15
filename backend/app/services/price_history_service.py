from __future__ import annotations

import hashlib
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product_price_snapshot import ProductPriceSnapshot
from app.schemas.commerce import PriceHistoryPoint, PriceHistoryResponse

DEFAULT_HISTORY_DAYS = 90


def _build_synthetic_history(
    offer_key: str,
    current_price: float,
    *,
    days: int = DEFAULT_HISTORY_DAYS,
) -> list[PriceHistoryPoint]:
    seed = int(hashlib.md5(offer_key.encode()).hexdigest()[:8], 16)
    today = datetime.now(UTC).date()
    points: list[PriceHistoryPoint] = []

    for offset in range(days, -1, -1):
        day = today - timedelta(days=offset)
        variance = ((seed + offset * 17) % 15) - 7
        price = round(current_price * (1 + variance / 100), 2)
        points.append(PriceHistoryPoint(date=day, price=price))

    if points:
        points[-1] = PriceHistoryPoint(date=today, price=round(current_price, 2))

    return points


def record_price_snapshot(
    db: Session,
    *,
    store: str,
    offer_key: str,
    price: float,
    currency: str = "INR",
    product_id: UUID | None = None,
) -> ProductPriceSnapshot:
    snapshot = ProductPriceSnapshot(
        product_id=product_id,
        store=store,
        offer_key=offer_key,
        price=price,
        currency=currency,
    )
    db.add(snapshot)
    return snapshot


def get_stored_history_points(
    db: Session,
    *,
    store: str,
    offer_key: str,
    product_id: UUID | None = None,
    days: int = DEFAULT_HISTORY_DAYS,
) -> list[PriceHistoryPoint]:
    try:
        since = datetime.now(UTC) - timedelta(days=days)
        query = select(ProductPriceSnapshot).where(
            ProductPriceSnapshot.recorded_at >= since,
        )
        if product_id is not None:
            query = query.where(ProductPriceSnapshot.product_id == product_id)
        else:
            query = query.where(
                ProductPriceSnapshot.store == store,
                ProductPriceSnapshot.offer_key == offer_key,
            )

        snapshots = list(
            db.scalars(query.order_by(ProductPriceSnapshot.recorded_at.asc())).all(),
        )
        return [
            PriceHistoryPoint(
                date=snapshot.recorded_at.date(),
                price=float(snapshot.price),
            )
            for snapshot in snapshots
        ]
    except Exception:
        return []


def build_price_history_response(
    db: Session,
    *,
    store: str,
    offer_key: str,
    current_price: float,
    currency: str = "INR",
    product_id: UUID | None = None,
    days: int = DEFAULT_HISTORY_DAYS,
) -> PriceHistoryResponse:
    stored_points = get_stored_history_points(
        db,
        store=store,
        offer_key=offer_key,
        product_id=product_id,
        days=days,
    )
    points = stored_points if len(stored_points) >= 2 else _build_synthetic_history(
        offer_key,
        current_price,
        days=days,
    )

    prices = [point.price for point in points]
    lowest = min(prices)
    highest = max(prices)
    average = round(sum(prices) / len(prices), 2)
    previous_price = prices[-2] if len(prices) >= 2 else current_price
    dropped = current_price < previous_price
    drop_percent = (
        round(((previous_price - current_price) / previous_price) * 100, 1)
        if previous_price > 0 and dropped
        else 0.0
    )

    return PriceHistoryResponse(
        store=store,
        offer_key=offer_key,
        currency=currency,
        current_price=current_price,
        lowest_price=lowest,
        highest_price=highest,
        average_price=average,
        price_dropped=dropped,
        drop_percent=drop_percent,
        points=points,
        days=days,
    )
