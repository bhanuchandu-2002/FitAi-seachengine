"""Behavioral scoring for Recommendation Engine V2.

Interaction weights contribute to brand, category, and product signal totals.
Each product receives a behavior score from 0-100, centered at 50 (neutral).

Final recommendation score:
    final_score = (V1 profile score x 0.70) + (behavior score x 0.30)
"""

from dataclasses import dataclass, field
from uuid import UUID

from app.models.product import Product
from app.models.product_interaction import InteractionType, ProductInteraction
from app.services.recommendation.scoring import ProductScore

# Interaction weights
LIKE_WEIGHT = 10.0
WISHLIST_WEIGHT = 12.0
CLICK_WEIGHT = 5.0
VIEW_WEIGHT = 2.0
DISLIKE_WEIGHT = -10.0

INTERACTION_WEIGHTS: dict[InteractionType, float] = {
    InteractionType.like: LIKE_WEIGHT,
    InteractionType.wishlist: WISHLIST_WEIGHT,
    InteractionType.click: CLICK_WEIGHT,
    InteractionType.view: VIEW_WEIGHT,
    InteractionType.dislike: DISLIKE_WEIGHT,
}

# Combined score weights
PROFILE_SCORE_WEIGHT = 0.70
BEHAVIOR_SCORE_WEIGHT = 0.30

# Neutral behavior score for cold start and unrelated products
NEUTRAL_BEHAVIOR_SCORE = 50.0

# Raw signal normalization bounds
MAX_POSITIVE_RAW_SIGNAL = 50.0
MAX_NEGATIVE_RAW_SIGNAL = 50.0

# Reason thresholds (weighted sums)
LIKE_REASON_THRESHOLD = 20.0
WISHLIST_REASON_THRESHOLD = 20.0
CLICK_REASON_THRESHOLD = 10.0
VIEW_REASON_THRESHOLD = 4.0

REASON_LIKE_SIMILAR = "You often like similar products"
REASON_WISHLIST_SIMILAR = "Similar to items in your wishlist"
REASON_CLICKED_SIMILAR = "Similar to products you've clicked"
REASON_VIEWED_SIMILAR = "Based on products you've viewed"


@dataclass
class WeightedSignals:
    weighted_sum: float = 0.0
    like_weight: float = 0.0
    wishlist_weight: float = 0.0
    click_weight: float = 0.0
    view_weight: float = 0.0
    dislike_weight: float = 0.0


@dataclass
class BehaviorContext:
    """Precomputed behavioral signals for a user."""

    has_interactions: bool
    brand_signals: dict[str, WeightedSignals] = field(default_factory=dict)
    category_signals: dict[str, WeightedSignals] = field(default_factory=dict)
    product_signals: dict[UUID, WeightedSignals] = field(default_factory=dict)


def _normalize(value: str | None) -> str:
    return value.strip().lower() if value else ""


def _get_weight(interaction_type: InteractionType) -> float:
    return INTERACTION_WEIGHTS[interaction_type]


def _apply_signal(
    signals: dict[str, WeightedSignals],
    key: str,
    interaction_type: InteractionType,
    weight: float,
) -> None:
    if not key:
        return

    entry = signals.setdefault(key, WeightedSignals())
    entry.weighted_sum += weight

    if interaction_type == InteractionType.like:
        entry.like_weight += weight
    elif interaction_type == InteractionType.wishlist:
        entry.wishlist_weight += weight
    elif interaction_type == InteractionType.click:
        entry.click_weight += weight
    elif interaction_type == InteractionType.view:
        entry.view_weight += weight
    elif interaction_type == InteractionType.dislike:
        entry.dislike_weight += abs(weight)


def _apply_product_signal(
    signals: dict[UUID, WeightedSignals],
    key: UUID,
    interaction_type: InteractionType,
    weight: float,
) -> None:
    entry = signals.setdefault(key, WeightedSignals())
    entry.weighted_sum += weight

    if interaction_type == InteractionType.like:
        entry.like_weight += weight
    elif interaction_type == InteractionType.wishlist:
        entry.wishlist_weight += weight
    elif interaction_type == InteractionType.click:
        entry.click_weight += weight
    elif interaction_type == InteractionType.view:
        entry.view_weight += weight
    elif interaction_type == InteractionType.dislike:
        entry.dislike_weight += abs(weight)


def build_behavior_context(
    interactions: list[tuple[ProductInteraction, Product]],
) -> BehaviorContext:
    """Build in-memory behavioral lookup structures from interaction history."""
    if not interactions:
        return BehaviorContext(has_interactions=False)

    brand_signals: dict[str, WeightedSignals] = {}
    category_signals: dict[str, WeightedSignals] = {}
    product_signals: dict[UUID, WeightedSignals] = {}

    for interaction, product in interactions:
        weight = _get_weight(interaction.interaction_type)
        _apply_product_signal(
            product_signals,
            interaction.product_id,
            interaction.interaction_type,
            weight,
        )
        _apply_signal(brand_signals, _normalize(product.brand), interaction.interaction_type, weight)
        _apply_signal(category_signals, _normalize(product.category), interaction.interaction_type, weight)

    return BehaviorContext(
        has_interactions=True,
        brand_signals=brand_signals,
        category_signals=category_signals,
        product_signals=product_signals,
    )


def _raw_behavior_signal(context: BehaviorContext, product: Product) -> float:
    raw_signal = 0.0

    product_signal = context.product_signals.get(product.id)
    if product_signal is not None:
        raw_signal += product_signal.weighted_sum

    brand_key = _normalize(product.brand)
    if brand_key:
        brand_signal = context.brand_signals.get(brand_key)
        if brand_signal is not None:
            raw_signal += brand_signal.weighted_sum

    category_key = _normalize(product.category)
    if category_key:
        category_signal = context.category_signals.get(category_key)
        if category_signal is not None:
            raw_signal += category_signal.weighted_sum

    return raw_signal


def _normalize_raw_signal(raw_signal: float) -> float:
    if raw_signal >= 0:
        score = NEUTRAL_BEHAVIOR_SCORE + (
            raw_signal / MAX_POSITIVE_RAW_SIGNAL
        ) * (100.0 - NEUTRAL_BEHAVIOR_SCORE)
    else:
        score = NEUTRAL_BEHAVIOR_SCORE + (
            raw_signal / MAX_NEGATIVE_RAW_SIGNAL
        ) * NEUTRAL_BEHAVIOR_SCORE

    return round(min(max(score, 0.0), 100.0), 2)


def _collect_behavior_reasons(
    context: BehaviorContext,
    product: Product,
) -> list[str]:
    reasons: list[str] = []
    brand_key = _normalize(product.brand)
    category_key = _normalize(product.category)

    like_weight = 0.0
    wishlist_weight = 0.0
    click_weight = 0.0
    view_weight = 0.0

    if brand_key:
        brand_entry = context.brand_signals.get(brand_key)
        if brand_entry is not None:
            like_weight = max(like_weight, brand_entry.like_weight)
            wishlist_weight = max(wishlist_weight, brand_entry.wishlist_weight)
            click_weight = max(click_weight, brand_entry.click_weight)
            view_weight = max(view_weight, brand_entry.view_weight)

    if category_key:
        category_entry = context.category_signals.get(category_key)
        if category_entry is not None:
            like_weight = max(like_weight, category_entry.like_weight)
            wishlist_weight = max(wishlist_weight, category_entry.wishlist_weight)
            click_weight = max(click_weight, category_entry.click_weight)
            view_weight = max(view_weight, category_entry.view_weight)

    product_entry = context.product_signals.get(product.id)
    if product_entry is not None:
        like_weight = max(like_weight, product_entry.like_weight)
        wishlist_weight = max(wishlist_weight, product_entry.wishlist_weight)
        click_weight = max(click_weight, product_entry.click_weight)
        view_weight = max(view_weight, product_entry.view_weight)

    if like_weight >= LIKE_REASON_THRESHOLD:
        reasons.append(REASON_LIKE_SIMILAR)
    if wishlist_weight >= WISHLIST_REASON_THRESHOLD:
        reasons.append(REASON_WISHLIST_SIMILAR)
    if click_weight >= CLICK_REASON_THRESHOLD:
        reasons.append(REASON_CLICKED_SIMILAR)
    if view_weight >= VIEW_REASON_THRESHOLD and REASON_LIKE_SIMILAR not in reasons:
        reasons.append(REASON_VIEWED_SIMILAR)

    return reasons


def score_product_behavior(
    context: BehaviorContext,
    product: Product,
) -> ProductScore:
    """Score a product from 0 to 100 based on behavioral interactions."""
    if not context.has_interactions:
        return ProductScore(score=NEUTRAL_BEHAVIOR_SCORE, reasons=[])

    raw_signal = _raw_behavior_signal(context, product)
    behavior_score = _normalize_raw_signal(raw_signal)
    reasons = _collect_behavior_reasons(context, product)

    return ProductScore(score=behavior_score, reasons=reasons)


def combine_scores(profile_score: float, behavior_score: float) -> float:
    """Combine V1 profile score and behavioral score into a final 0-100 score."""
    final_score = (
        profile_score * PROFILE_SCORE_WEIGHT
        + behavior_score * BEHAVIOR_SCORE_WEIGHT
    )
    return round(min(max(final_score, 0.0), 100.0), 2)
