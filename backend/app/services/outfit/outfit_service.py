import logging

from app.schemas.outfit import (
    OutfitItemInput,
    OutfitRecommendationResponse,
    OutfitRecommendedProduct,
    RecommendedSearchItem,
)
from app.services.outfit.rules import (
    OutfitSuggestion,
    build_outfit_plan,
    normalize_item,
    normalize_occasion,
)
from app.services.product_search.base import ProductSearchProvider
from app.services.product_search.factory import get_product_search_provider
from app.services.product_search.schemas import ProductSearchResult

logger = logging.getLogger(__name__)

DEFAULT_PRODUCTS_PER_RECOMMENDATION = 12
SEARCH_FETCH_BUFFER_MULTIPLIER = 2


def _map_search_result_to_outfit_product(
    result: ProductSearchResult,
) -> OutfitRecommendedProduct:
    return OutfitRecommendedProduct(
        external_id=result.external_id,
        title=result.title,
        price=result.price,
        currency=result.currency,
        image_url=str(result.image_url) if result.image_url is not None else None,
        product_url=str(result.product_url),
        seller=result.seller,
    )


def _search_products_for_suggestion(
    provider: ProductSearchProvider,
    suggestion: OutfitSuggestion,
    *,
    products_per_recommendation: int,
    seen_external_ids: set[str],
) -> list[OutfitRecommendedProduct]:
    fetch_limit = max(
        products_per_recommendation,
        products_per_recommendation * SEARCH_FETCH_BUFFER_MULTIPLIER,
    )

    try:
        search_results = provider.search_products(suggestion.query, limit=fetch_limit)
    except Exception:
        logger.warning(
            "Product search failed for outfit recommendation query=%r",
            suggestion.query,
            exc_info=True,
        )
        return []

    products: list[OutfitRecommendedProduct] = []
    for result in search_results:
        if result.external_id in seen_external_ids:
            continue

        seen_external_ids.add(result.external_id)
        products.append(_map_search_result_to_outfit_product(result))
        if len(products) >= products_per_recommendation:
            break

    return products


def _attach_products_to_suggestions(
    suggestions: list[OutfitSuggestion],
    provider: ProductSearchProvider,
    *,
    products_per_recommendation: int,
) -> list[RecommendedSearchItem]:
    seen_external_ids: set[str] = set()
    recommended_items: list[RecommendedSearchItem] = []

    for suggestion in suggestions:
        products = _search_products_for_suggestion(
            provider,
            suggestion,
            products_per_recommendation=products_per_recommendation,
            seen_external_ids=seen_external_ids,
        )
        recommended_items.append(
            RecommendedSearchItem(
                query=suggestion.query,
                category=suggestion.category,
                products=products,
            )
        )

    return recommended_items


def generate_outfit_recommendation(
    items: list[OutfitItemInput],
    occasion: str | None = None,
    *,
    product_search_provider: ProductSearchProvider | None = None,
    products_per_recommendation: int = DEFAULT_PRODUCTS_PER_RECOMMENDATION,
) -> OutfitRecommendationResponse:
    """Build a deterministic outfit recommendation from all supplied items."""
    normalized_items = [
        normalize_item(
            category=item.category,
            color=item.color,
            style=item.style,
        )
        for item in items
    ]
    normalized_occasion = normalize_occasion(occasion)

    suggestions, recommendation = build_outfit_plan(
        normalized_items,
        normalized_occasion,
    )

    provider = product_search_provider or get_product_search_provider()
    recommended_items = _attach_products_to_suggestions(
        suggestions,
        provider,
        products_per_recommendation=products_per_recommendation,
    )

    return OutfitRecommendationResponse(
        recommendation=recommendation,
        recommended_items=recommended_items,
    )
