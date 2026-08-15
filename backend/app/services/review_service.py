from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.product import Product
from app.models.product_review import ProductReview
from app.models.user import User


class ReviewAlreadyExistsError(Exception):
    pass


def _author_name(user: User) -> str:
    parts = user.full_name.strip().split()
    if not parts:
        return "FitAI Shopper"
    if len(parts) == 1:
        return parts[0]
    return f"{parts[0]} {parts[-1][0]}."


def list_product_reviews(db: Session, product_id: UUID, *, limit: int = 20) -> tuple[list[ProductReview], dict]:
    stmt = (
        select(ProductReview, User)
        .join(User, User.id == ProductReview.user_id)
        .where(ProductReview.product_id == product_id)
        .order_by(ProductReview.created_at.desc())
        .limit(limit)
    )
    rows = list(db.execute(stmt).all())
    reviews = [row[0] for row in rows]

    breakdown = {str(star): 0 for star in range(5, 0, -1)}
    avg_stmt = select(ProductReview.rating, func.count()).where(
        ProductReview.product_id == product_id
    ).group_by(ProductReview.rating)
    for rating, count in db.execute(avg_stmt).all():
        breakdown[str(int(rating))] = int(count)

    total = sum(breakdown.values())
    average = 0.0
    if total > 0:
        average = sum(int(star) * count for star, count in breakdown.items()) / total

    return reviews, {"average_rating": average, "rating_breakdown": breakdown, "total": total}


def create_product_review(
    db: Session,
    user: User,
    product_id: UUID,
    *,
    rating: int,
    body: str,
    title: str | None,
    size_purchased: str | None,
    fit_feedback: str | None,
) -> ProductReview:
    product = db.scalar(select(Product).where(Product.id == product_id, Product.is_active.is_(True)))
    if product is None:
        raise ValueError("Product not found")

    existing = db.scalar(
        select(ProductReview).where(
            ProductReview.user_id == user.id,
            ProductReview.product_id == product_id,
        )
    )
    if existing is not None:
        raise ReviewAlreadyExistsError()

    review = ProductReview(
        user_id=user.id,
        product_id=product_id,
        rating=rating,
        title=title,
        body=body,
        size_purchased=size_purchased,
        fit_feedback=fit_feedback,
        is_verified=True,
    )
    db.add(review)
    db.flush()

    avg_rating, count = db.execute(
        select(func.avg(ProductReview.rating), func.count()).where(
            ProductReview.product_id == product_id
        )
    ).one()
    product.rating = round(float(avg_rating or rating), 1)
    product.review_count = int(count or 0)

    db.commit()
    db.refresh(review)
    return review


def get_review_author_name(db: Session, review: ProductReview) -> str:
    user = db.scalar(select(User).where(User.id == review.user_id))
    return _author_name(user) if user else "FitAI Shopper"
