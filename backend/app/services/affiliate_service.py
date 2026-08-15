from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.affiliate_click import AffiliateClick, AffiliateClickContext
from app.models.product import Product
from app.schemas.affiliate import AffiliateStatsResponse, TopProductClickStat
from app.services.product_service import ProductNotFoundError


class ProductInactiveError(Exception):
    pass


class AffiliateClickNotFoundError(Exception):
    pass


def resolve_destination_url(product: Product) -> str:
    if product.affiliate_url:
        return str(product.affiliate_url)
    return str(product.product_url)


def record_affiliate_click(
    db: Session,
    product_id: UUID,
    *,
    click_context: AffiliateClickContext,
    user_id: UUID | None = None,
    session_id: str | None = None,
    referrer: str | None = None,
) -> AffiliateClick:
    product = db.scalar(select(Product).where(Product.id == product_id))
    if product is None:
        raise ProductNotFoundError()
    if not product.is_active:
        raise ProductInactiveError()

    affiliate_click = AffiliateClick(
        user_id=user_id,
        product_id=product.id,
        source=product.source,
        click_context=click_context,
        destination_url=resolve_destination_url(product),
        session_id=session_id,
        referrer=referrer,
    )
    db.add(affiliate_click)
    db.commit()
    db.refresh(affiliate_click)
    return affiliate_click


def get_affiliate_click(db: Session, click_id: UUID) -> AffiliateClick:
    affiliate_click = db.scalar(
        select(AffiliateClick).where(AffiliateClick.id == click_id)
    )
    if affiliate_click is None:
        raise AffiliateClickNotFoundError()
    return affiliate_click


def get_affiliate_stats(db: Session, *, top_products_limit: int = 5) -> AffiliateStatsResponse:
    total_clicks = db.scalar(select(func.count()).select_from(AffiliateClick)) or 0
    unique_users = (
        db.scalar(
            select(func.count(func.distinct(AffiliateClick.user_id))).where(
                AffiliateClick.user_id.is_not(None)
            )
        )
        or 0
    )

    source_rows = db.execute(
        select(AffiliateClick.source, func.count())
        .group_by(AffiliateClick.source)
        .order_by(AffiliateClick.source)
    ).all()
    clicks_by_source = {source: count for source, count in source_rows}

    context_rows = db.execute(
        select(AffiliateClick.click_context, func.count())
        .group_by(AffiliateClick.click_context)
        .order_by(AffiliateClick.click_context)
    ).all()
    clicks_by_context = {
        context.value if hasattr(context, "value") else str(context): count
        for context, count in context_rows
    }

    top_product_rows = db.execute(
        select(
            AffiliateClick.product_id,
            Product.title,
            func.count().label("click_count"),
        )
        .join(Product, Product.id == AffiliateClick.product_id)
        .group_by(AffiliateClick.product_id, Product.title)
        .order_by(func.count().desc(), Product.title.asc())
        .limit(top_products_limit)
    ).all()

    top_products = [
        TopProductClickStat(
            product_id=product_id,
            title=title,
            click_count=click_count,
        )
        for product_id, title, click_count in top_product_rows
    ]

    return AffiliateStatsResponse(
        total_clicks=total_clicks,
        unique_users=unique_users,
        clicks_by_source=clicks_by_source,
        clicks_by_context=clicks_by_context,
        top_products=top_products,
    )
