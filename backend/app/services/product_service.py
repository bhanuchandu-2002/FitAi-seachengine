from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate, SortBy

ALLOWED_SORT_VALUES: set[str] = {"price_asc", "price_desc", "rating_desc", "newest"}


class ProductNotFoundError(Exception):
    pass


class InvalidSortError(Exception):
    pass


def _apply_sort(query, sort_by: SortBy):
    if sort_by == "price_asc":
        return query.order_by(Product.price.asc())
    if sort_by == "price_desc":
        return query.order_by(Product.price.desc())
    if sort_by == "rating_desc":
        return query.order_by(Product.rating.desc().nullslast())
    return query.order_by(Product.created_at.desc())


def create_product(db: Session, product_data: ProductCreate) -> Product:
    product = Product(**product_data.model_dump(mode="json"))
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def get_product(db: Session, product_id: UUID) -> Product:
    product = db.scalar(select(Product).where(Product.id == product_id))
    if product is None:
        raise ProductNotFoundError()
    return product


def list_products(
    db: Session,
    *,
    category: str | None = None,
    subcategory: str | None = None,
    gender: str | None = None,
    brand: str | None = None,
    source: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    min_rating: float | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_by: str = "newest",
) -> tuple[list[Product], int]:
    if sort_by not in ALLOWED_SORT_VALUES:
        raise InvalidSortError()

    query = select(Product)

    if category is not None:
        query = query.where(Product.category == category)
    if subcategory is not None:
        query = query.where(Product.subcategory == subcategory)
    if gender is not None:
        query = query.where(Product.gender == gender)
    if brand is not None:
        query = query.where(Product.brand == brand)
    if source is not None:
        query = query.where(Product.source == source)
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
    if min_rating is not None:
        query = query.where(Product.rating >= min_rating)
    if is_active is not None:
        query = query.where(Product.is_active == is_active)

    count_query = select(func.count()).select_from(query.subquery())
    total = db.scalar(count_query) or 0

    query = _apply_sort(query, sort_by)  # type: ignore[arg-type]
    offset = (page - 1) * page_size
    products = list(db.scalars(query.offset(offset).limit(page_size)).all())

    return products, total


def update_product(
    db: Session,
    product_id: UUID,
    product_data: ProductUpdate,
) -> Product:
    product = get_product(db, product_id)
    update_data = product_data.model_dump(exclude_unset=True, mode="json")

    for field, value in update_data.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, product_id: UUID) -> None:
    product = get_product(db, product_id)
    db.delete(product)
    db.commit()
