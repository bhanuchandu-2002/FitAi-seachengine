from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.product import Product
from app.models.product_interaction import InteractionType, ProductInteraction
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.wishlist import WishlistItem
from app.schemas.product import ProductResponse
from app.schemas.recommendation import ProductAlternative, RecommendationResult
from app.services.ai.ai_service import enrich_recommendations_with_ai
from app.services.recommendation.behavior_scoring import (
    build_behavior_context,
    combine_scores,
    score_product_behavior,
)
from app.services.recommendation.scoring import score_product

MAX_CANDIDATE_PRODUCTS = 500


class ProfileRequiredError(Exception):
    pass


def _load_user_interactions_with_products(
    db: Session,
    user: User,
) -> list[tuple[ProductInteraction, Product]]:
    """Load interaction history and related products in a single query."""
    stmt = (
        select(ProductInteraction, Product)
        .join(Product, Product.id == ProductInteraction.product_id)
        .where(ProductInteraction.user_id == user.id)
        .order_by(ProductInteraction.created_at.desc())
    )
    interactions = list(db.execute(stmt).all())

    wishlist_stmt = (
        select(WishlistItem, Product)
        .join(Product, Product.id == WishlistItem.product_id)
        .where(WishlistItem.user_id == user.id)
        .order_by(WishlistItem.created_at.desc())
    )
    for wishlist_item, product in db.execute(wishlist_stmt).all():
        synthetic = ProductInteraction(
            id=wishlist_item.id,
            user_id=user.id,
            product_id=product.id,
            interaction_type=InteractionType.wishlist,
            created_at=wishlist_item.created_at,
        )
        interactions.append((synthetic, product))

    return interactions


def _merge_reasons(*reason_groups: list[str]) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for reasons in reason_groups:
        for reason in reasons:
            if reason not in seen:
                seen.add(reason)
                merged.append(reason)
    return merged


def _find_alternatives(
    current: RecommendationResult,
    scored_results: list[RecommendationResult],
    *,
    limit: int = 2,
) -> list[ProductAlternative]:
    current_product = current.product
    candidates: list[ProductAlternative] = []

    for candidate in scored_results:
        if candidate.product.id == current_product.id:
            continue
        if candidate.product.category != current_product.category:
            continue
        if abs(candidate.score - current.score) > 20:
            continue
        candidates.append(
            ProductAlternative(
                product=candidate.product,
                score=candidate.score,
            )
        )

    candidates.sort(key=lambda item: item.score, reverse=True)
    return candidates[:limit]


def _attach_alternatives(
    results: list[RecommendationResult],
    scored_results: list[RecommendationResult],
) -> list[RecommendationResult]:
    enriched: list[RecommendationResult] = []
    for result in results:
        enriched.append(
            RecommendationResult(
                product=result.product,
                score=result.score,
                reasons=result.reasons,
                ai_insight=result.ai_insight,
                alternatives=_find_alternatives(result, scored_results),
            )
        )
    return enriched


def get_recommendations(
    db: Session,
    user: User,
    *,
    category: str | None = None,
    limit: int = 10,
) -> list[RecommendationResult]:
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if profile is None:
        raise ProfileRequiredError()

    interactions = _load_user_interactions_with_products(db, user)
    behavior_context = build_behavior_context(interactions)

    query = select(Product).where(Product.is_active.is_(True))
    if category is not None:
        query = query.where(Product.category == category)

    products = list(db.scalars(query.limit(MAX_CANDIDATE_PRODUCTS)).all())
    if not products:
        return []

    scored_results: list[RecommendationResult] = []
    for product in products:
        profile_result = score_product(profile, product)
        behavior_result = score_product_behavior(behavior_context, product)
        final_score = combine_scores(profile_result.score, behavior_result.score)

        scored_results.append(
            RecommendationResult(
                product=ProductResponse.model_validate(product),
                score=final_score,
                reasons=_merge_reasons(profile_result.reasons, behavior_result.reasons),
            )
        )

    scored_results.sort(key=lambda item: item.score, reverse=True)
    final_results = scored_results[:limit]

    if not settings.AI_ENABLED:
        return _attach_alternatives(final_results, scored_results)

    ai_candidates = scored_results[: settings.AI_CANDIDATE_LIMIT]
    enriched = enrich_recommendations_with_ai(
        profile,
        behavior_context,
        final_results,
        ai_candidates=ai_candidates,
    )
    return _attach_alternatives(enriched, scored_results)
