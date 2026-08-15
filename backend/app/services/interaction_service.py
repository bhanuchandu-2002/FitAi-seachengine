from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.product_interaction import InteractionType, ProductInteraction
from app.models.user import User
from app.schemas.product import ProductResponse
from app.services.product_service import ProductNotFoundError


def record_interaction(
    db: Session,
    user: User,
    product_id: UUID,
    interaction_type: InteractionType,
) -> ProductInteraction:
    product = db.scalar(select(Product).where(Product.id == product_id))
    if product is None:
        raise ProductNotFoundError()

    interaction = ProductInteraction(
        user_id=user.id,
        product_id=product_id,
        interaction_type=interaction_type,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def get_user_interactions(
    db: Session,
    user: User,
    *,
    interaction_type: InteractionType | None = None,
    limit: int = 50,
) -> list[ProductInteraction]:
    query = select(ProductInteraction).where(ProductInteraction.user_id == user.id)

    if interaction_type is not None:
        query = query.where(ProductInteraction.interaction_type == interaction_type)

    query = (
        query.order_by(ProductInteraction.created_at.desc())
        .limit(limit)
    )

    return list(db.scalars(query).all())


def get_product_interactions(
    db: Session,
    product_id: UUID,
    *,
    interaction_type: InteractionType | None = None,
    limit: int = 50,
) -> list[ProductInteraction]:
    query = select(ProductInteraction).where(
        ProductInteraction.product_id == product_id
    )

    if interaction_type is not None:
        query = query.where(ProductInteraction.interaction_type == interaction_type)

    query = (
        query.order_by(ProductInteraction.created_at.desc())
        .limit(limit)
    )

    return list(db.scalars(query).all())


def get_recently_viewed_products(
    db: Session,
    user: User,
    *,
    limit: int = 8,
) -> list[ProductResponse]:
    interactions = get_user_interactions(
        db,
        user,
        interaction_type=InteractionType.view,
        limit=200,
    )

    seen: set[UUID] = set()
    products: list[ProductResponse] = []

    for interaction in interactions:
        if interaction.product_id in seen:
            continue
        seen.add(interaction.product_id)

        product = db.scalar(select(Product).where(Product.id == interaction.product_id))
        if product is None or not product.is_active:
            continue

        products.append(ProductResponse.model_validate(product))
        if len(products) >= limit:
            break

    return products
