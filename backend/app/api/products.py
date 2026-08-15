from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.product import Product
from app.schemas.product import (
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductUpdate,
    SortBy,
)
from app.services.product_service import (
    InvalidSortError,
    ProductNotFoundError,
    create_product,
    delete_product,
    get_product,
    list_products,
    update_product,
)

router = APIRouter(prefix="/api/v1/products", tags=["products"])


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product_endpoint(
    product_data: ProductCreate,
    db: Session = Depends(get_db),
) -> Product:
    return create_product(db, product_data)


@router.get("", response_model=ProductListResponse)
def list_products_endpoint(
    category: str | None = None,
    subcategory: str | None = None,
    gender: str | None = None,
    brand: str | None = None,
    source: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    min_rating: float | None = None,
    is_active: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: SortBy = "newest",
    db: Session = Depends(get_db),
) -> ProductListResponse:
    try:
        products, total = list_products(
            db,
            category=category,
            subcategory=subcategory,
            gender=gender,
            brand=brand,
            source=source,
            min_price=min_price,
            max_price=max_price,
            min_rating=min_rating,
            is_active=is_active,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
        )
    except InvalidSortError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Unsupported sort value",
        ) from None

    return ProductListResponse(
        items=products,
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/{product_id}", response_model=ProductResponse)
def get_product_endpoint(
    product_id: UUID,
    db: Session = Depends(get_db),
) -> Product:
    try:
        return get_product(db, product_id)
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None


@router.put("/{product_id}", response_model=ProductResponse)
def update_product_endpoint(
    product_id: UUID,
    product_data: ProductUpdate,
    db: Session = Depends(get_db),
) -> Product:
    try:
        return update_product(db, product_id, product_data)
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product_endpoint(
    product_id: UUID,
    db: Session = Depends(get_db),
) -> Response:
    try:
        delete_product(db, product_id)
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None

    return Response(status_code=status.HTTP_204_NO_CONTENT)
