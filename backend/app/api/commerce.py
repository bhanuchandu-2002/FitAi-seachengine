from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.commerce import (
    CouponListResponse,
    PriceAlertCreate,
    PriceAlertCreateResponse,
    PriceAlertListResponse,
    PriceAlertResponse,
    PriceHistoryResponse,
)
from app.services.commerce_service import (
    PriceAlertAlreadyExistsError,
    PriceAlertNotFoundError,
    create_price_alert,
    delete_price_alert,
    list_coupons,
    list_user_price_alerts,
)
from app.services.email_service import send_price_alert_confirmation_email
from app.services.price_history_service import build_price_history_response
from app.services.product_service import ProductNotFoundError, get_product

router = APIRouter(prefix="/api/v1", tags=["commerce"])


@router.get("/price-history/products/{product_id}", response_model=PriceHistoryResponse)
def product_price_history_endpoint(
    product_id: UUID,
    days: int = Query(90, ge=7, le=180),
    db: Session = Depends(get_db),
) -> PriceHistoryResponse:
    try:
        product = get_product(db, product_id)
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None

    return build_price_history_response(
        db,
        store="FitAI Catalog",
        offer_key=str(product.id),
        current_price=float(product.price),
        currency=product.currency,
        product_id=product.id,
        days=days,
    )


@router.get("/price-history/offers", response_model=PriceHistoryResponse)
def offer_price_history_endpoint(
    store: str = Query(..., min_length=1, max_length=100),
    offer_key: str = Query(..., min_length=1, max_length=255),
    current_price: float = Query(..., gt=0),
    currency: str = Query("INR", min_length=3, max_length=3),
    days: int = Query(90, ge=7, le=180),
    db: Session = Depends(get_db),
) -> PriceHistoryResponse:
    return build_price_history_response(
        db,
        store=store,
        offer_key=offer_key,
        current_price=current_price,
        currency=currency,
        days=days,
    )


@router.get("/coupons", response_model=CouponListResponse)
def list_coupons_endpoint(
    store: str | None = Query(None, max_length=100),
) -> CouponListResponse:
    items = list_coupons(store)
    return CouponListResponse(items=items, total=len(items))


@router.get("/price-alerts", response_model=PriceAlertListResponse)
def list_price_alerts_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PriceAlertListResponse:
    items = list_user_price_alerts(db, current_user)
    response_items = [PriceAlertResponse.model_validate(item) for item in items]
    return PriceAlertListResponse(items=response_items, total=len(response_items))


@router.post(
    "/price-alerts",
    response_model=PriceAlertCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_price_alert_endpoint(
    payload: PriceAlertCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PriceAlertCreateResponse:
    try:
        alert = create_price_alert(
            db,
            current_user,
            product_id=payload.product_id,
            store=payload.store,
            offer_key=payload.offer_key,
            product_title=payload.product_title,
            product_url=payload.product_url,
            target_price=payload.target_price,
            currency=payload.currency,
        )
    except PriceAlertAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You are already tracking this product",
        ) from None

    send_price_alert_confirmation_email(
        current_user.email,
        product_title=payload.product_title,
        store=payload.store,
        target_price=payload.target_price,
        currency=payload.currency,
    )

    return PriceAlertCreateResponse(
        alert=PriceAlertResponse.model_validate(alert),
        message="Price drop alert set. We'll notify you when the price hits your target.",
    )


@router.delete("/price-alerts/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_price_alert_endpoint(
    alert_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    try:
        delete_price_alert(db, current_user, alert_id)
    except PriceAlertNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Price alert not found",
        ) from None
