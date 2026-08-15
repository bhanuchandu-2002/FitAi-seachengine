from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_optional_user
from app.core.config import settings
from app.database.session import get_db
from app.models.affiliate_click import AffiliateClickContext
from app.models.user import User
from app.schemas.affiliate import (
    AffiliateClickRecordResponse,
    AffiliateClickResponse,
    AffiliateStatsResponse,
)
from app.services.affiliate_service import (
    AffiliateClickNotFoundError,
    ProductInactiveError,
    get_affiliate_click,
    get_affiliate_stats,
    record_affiliate_click,
)
from app.services.product_service import ProductNotFoundError

router = APIRouter(prefix="/api/v1/affiliate", tags=["affiliate"])


@router.post("/click/{product_id}", response_model=AffiliateClickResponse)
def create_affiliate_click(
    product_id: UUID,
    context: AffiliateClickContext = Query(
        default=AffiliateClickContext.product_detail,
        alias="context",
    ),
    session_id: str | None = Query(default=None, max_length=255),
    referrer: str | None = Query(default=None, max_length=500),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> AffiliateClickResponse:
    try:
        affiliate_click = record_affiliate_click(
            db,
            product_id,
            click_context=context,
            user_id=current_user.id if current_user is not None else None,
            session_id=session_id,
            referrer=referrer,
        )
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None
    except ProductInactiveError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Product is not active",
        ) from None

    return AffiliateClickResponse(
        click_id=affiliate_click.id,
        product_id=affiliate_click.product_id,
        source=affiliate_click.source,
        click_context=affiliate_click.click_context,
        destination_url=affiliate_click.destination_url,
    )


@router.get("/clicks/{click_id}", response_model=AffiliateClickRecordResponse)
def get_affiliate_click_endpoint(
    click_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> AffiliateClickRecordResponse:
    if not settings.DEBUG:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not found",
        )

    try:
        affiliate_click = get_affiliate_click(db, click_id)
    except AffiliateClickNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Affiliate click not found",
        ) from None

    return AffiliateClickRecordResponse.model_validate(affiliate_click)


@router.get("/stats", response_model=AffiliateStatsResponse)
def get_affiliate_stats_endpoint(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> AffiliateStatsResponse:
    if not settings.DEBUG:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not found",
        )

    return get_affiliate_stats(db)
