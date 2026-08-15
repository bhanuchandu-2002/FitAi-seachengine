from dataclasses import asdict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.cart import CartItemCreate, CartItemResponse, CartItemUpdate, CartResponse
from app.schemas.delivery import DeliveryCheckRequest, DeliveryCheckResponse
from app.schemas.order import CheckoutRequest, OrderListResponse, OrderResponse
from app.schemas.product import ProductResponse
from app.schemas.review import ReviewCreate, ReviewListResponse, ReviewResponse
from app.services.cart_service import (
    CartItemNotFoundError,
    add_to_cart,
    get_user_cart,
    remove_cart_item,
    update_cart_item,
)
from app.services.delivery_service import check_pincode_delivery
from app.services.order_service import create_order_from_cart, get_user_order, list_user_orders
from app.services.product_service import ProductNotFoundError
from app.services.review_service import (
    ReviewAlreadyExistsError,
    create_product_review,
    get_review_author_name,
    list_product_reviews,
)

router = APIRouter(tags=["marketplace"])


@router.get("/api/v1/delivery/check", response_model=DeliveryCheckResponse)
def delivery_check_endpoint(
    pincode: str = Query(..., min_length=6, max_length=6),
    order_total: float = Query(0, ge=0),
) -> DeliveryCheckResponse:
    result = check_pincode_delivery(pincode, order_total)
    return DeliveryCheckResponse.model_validate(asdict(result))


@router.post("/api/v1/delivery/check", response_model=DeliveryCheckResponse)
def delivery_check_post_endpoint(payload: DeliveryCheckRequest) -> DeliveryCheckResponse:
    result = check_pincode_delivery(payload.pincode, payload.order_total)
    return DeliveryCheckResponse.model_validate(asdict(result))


@router.get("/api/v1/products/{product_id}/reviews", response_model=ReviewListResponse)
def list_reviews_endpoint(
    product_id: UUID,
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> ReviewListResponse:
    reviews, meta = list_product_reviews(db, product_id, limit=limit)
    items = [
        ReviewResponse(
            id=review.id,
            product_id=review.product_id,
            rating=review.rating,
            title=review.title,
            body=review.body,
            size_purchased=review.size_purchased,
            fit_feedback=review.fit_feedback,
            is_verified=review.is_verified,
            helpful_count=review.helpful_count,
            created_at=review.created_at,
            author_name=get_review_author_name(db, review),
        )
        for review in reviews
    ]
    return ReviewListResponse(
        items=items,
        total=meta["total"],
        average_rating=meta["average_rating"],
        rating_breakdown=meta["rating_breakdown"],
    )


@router.post(
    "/api/v1/products/{product_id}/reviews",
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_review_endpoint(
    product_id: UUID,
    payload: ReviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    try:
        review = create_product_review(
            db,
            current_user,
            product_id,
            rating=payload.rating,
            body=payload.body,
            title=payload.title,
            size_purchased=payload.size_purchased,
            fit_feedback=payload.fit_feedback,
        )
    except ReviewAlreadyExistsError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You already reviewed this product") from None
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from None

    return ReviewResponse(
        id=review.id,
        product_id=review.product_id,
        rating=review.rating,
        title=review.title,
        body=review.body,
        size_purchased=review.size_purchased,
        fit_feedback=review.fit_feedback,
        is_verified=review.is_verified,
        helpful_count=review.helpful_count,
        created_at=review.created_at,
        author_name=get_review_author_name(db, review),
    )


@router.get("/api/v1/cart", response_model=CartResponse)
def get_cart_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    items = get_user_cart(db, current_user)
    subtotal = sum(float(item.product.price) * item.quantity for item in items)
    return CartResponse(
        items=[
            CartItemResponse(
                id=item.id,
                product_id=item.product_id,
                quantity=item.quantity,
                size=item.size,
                created_at=item.created_at,
                updated_at=item.updated_at,
                product=ProductResponse.model_validate(item.product),
            )
            for item in items
        ],
        item_count=sum(item.quantity for item in items),
        subtotal=subtotal,
        currency=items[0].product.currency if items else "INR",
    )


@router.post("/api/v1/cart", response_model=CartItemResponse, status_code=status.HTTP_201_CREATED)
def add_cart_item_endpoint(
    payload: CartItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartItemResponse:
    try:
        item = add_to_cart(
            db,
            current_user,
            payload.product_id,
            quantity=payload.quantity,
            size=payload.size,
        )
    except ProductNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found") from None

    return CartItemResponse(
        id=item.id,
        product_id=item.product_id,
        quantity=item.quantity,
        size=item.size,
        created_at=item.created_at,
        updated_at=item.updated_at,
        product=ProductResponse.model_validate(item.product),
    )


@router.patch("/api/v1/cart/{item_id}", response_model=CartItemResponse)
def update_cart_item_endpoint(
    item_id: UUID,
    payload: CartItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartItemResponse:
    try:
        item = update_cart_item(db, current_user, item_id, quantity=payload.quantity)
    except CartItemNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found") from None

    return CartItemResponse(
        id=item.id,
        product_id=item.product_id,
        quantity=item.quantity,
        size=item.size,
        created_at=item.created_at,
        updated_at=item.updated_at,
        product=ProductResponse.model_validate(item.product),
    )


@router.delete("/api/v1/cart/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_cart_item_endpoint(
    item_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    try:
        remove_cart_item(db, current_user, item_id)
    except CartItemNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found") from None


@router.post("/api/v1/checkout", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def checkout_endpoint(
    payload: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    try:
        order = create_order_from_cart(
            db,
            current_user,
            payment_method=payload.payment_method,
            shipping_name=payload.shipping_name,
            shipping_phone=payload.shipping_phone,
            shipping_address=payload.shipping_address,
            shipping_city=payload.shipping_city,
            shipping_state=payload.shipping_state,
            shipping_pincode=payload.shipping_pincode,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from None

    return OrderResponse.model_validate(order)


@router.get("/api/v1/orders", response_model=OrderListResponse)
def list_orders_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderListResponse:
    orders = list_user_orders(db, current_user)
    return OrderListResponse(
        items=[OrderResponse.model_validate(order) for order in orders],
        total=len(orders),
    )


@router.get("/api/v1/orders/{order_id}", response_model=OrderResponse)
def get_order_endpoint(
    order_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    order = get_user_order(db, current_user, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return OrderResponse.model_validate(order)
