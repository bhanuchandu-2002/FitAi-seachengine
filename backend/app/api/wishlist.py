from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.product import ProductResponse
from app.schemas.wishlist import (
    WishlistItemResponse,
    WishlistItemWithProductResponse,
    WishlistListResponse,
    WishlistStatusResponse,
)
from app.services.product_service import ProductNotFoundError
from app.services.wishlist_service import (
    WishlistItemAlreadyExistsError,
    WishlistItemNotFoundError,
    add_to_wishlist,
    get_user_wishlist,
    is_product_in_wishlist,
    remove_from_wishlist,
)

router = APIRouter(prefix="/api/v1/wishlist", tags=["wishlist"])


@router.get("", response_model=WishlistListResponse)
def list_wishlist_endpoint(
    limit: int = Query(100, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WishlistListResponse:
    items = get_user_wishlist(db, current_user, limit=limit)
    response_items = [
        WishlistItemWithProductResponse(
            id=item.id,
            product_id=item.product_id,
            created_at=item.created_at,
            product=ProductResponse.model_validate(item.product),
        )
        for item in items
    ]
    return WishlistListResponse(items=response_items, total=len(response_items))


@router.post(
    "/{product_id}",
    response_model=WishlistItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_wishlist_item_endpoint(
    product_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WishlistItemResponse:
    try:
        item = add_to_wishlist(db, current_user, product_id)
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None
    except WishlistItemAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product already in wishlist",
        ) from None

    return WishlistItemResponse.model_validate(item)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_wishlist_item_endpoint(
    product_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    try:
        remove_from_wishlist(db, current_user, product_id)
    except WishlistItemNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not in wishlist",
        ) from None


@router.get("/{product_id}/status", response_model=WishlistStatusResponse)
def wishlist_status_endpoint(
    product_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WishlistStatusResponse:
    return WishlistStatusResponse(
        product_id=product_id,
        in_wishlist=is_product_in_wishlist(db, current_user, product_id),
    )
