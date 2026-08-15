import logging
from uuid import UUID

from app.models.user_profile import UserProfile
from app.schemas.ai import (
    AIAnalysisRequest,
    AIAnalysisResponse,
    AIInsight,
    BehavioralPreferenceContext,
    CandidateProductContext,
    UserPreferenceContext,
)
from app.schemas.recommendation import RecommendationResult
from app.services.ai.factory import get_ai_provider
from app.services.recommendation.behavior_scoring import BehaviorContext, WeightedSignals

logger = logging.getLogger(__name__)

LIKE_SIGNAL_THRESHOLD = 20.0
CLICK_SIGNAL_THRESHOLD = 10.0
VIEW_SIGNAL_THRESHOLD = 4.0
DISLIKE_SIGNAL_THRESHOLD = 10.0


def build_user_preference_context(profile: UserProfile) -> UserPreferenceContext:
    return UserPreferenceContext(
        gender=profile.gender,
        body_type=profile.body_type,
        preferred_styles=profile.preferred_styles or [],
        preferred_colors=profile.preferred_colors or [],
        preferred_brands=profile.preferred_brands or [],
        budget_min=float(profile.budget_min) if profile.budget_min is not None else None,
        budget_max=float(profile.budget_max) if profile.budget_max is not None else None,
    )


def _brands_from_signals(
    signals: dict[str, WeightedSignals],
    *,
    like_threshold: float = 0.0,
    click_threshold: float = 0.0,
    view_threshold: float = 0.0,
    dislike_threshold: float = 0.0,
) -> tuple[list[str], list[str], list[str], list[str]]:
    liked: list[str] = []
    clicked: list[str] = []
    viewed: list[str] = []
    disliked: list[str] = []

    for brand, entry in signals.items():
        if entry.like_weight >= like_threshold:
            liked.append(brand)
        if entry.click_weight >= click_threshold:
            clicked.append(brand)
        if entry.view_weight >= view_threshold:
            viewed.append(brand)
        if entry.dislike_weight >= dislike_threshold:
            disliked.append(brand)

    return liked, clicked, viewed, disliked


def build_behavioral_preference_context(
    behavior_context: BehaviorContext,
) -> BehavioralPreferenceContext:
    if not behavior_context.has_interactions:
        return BehavioralPreferenceContext()

    liked_brands, clicked_brands, viewed_brands, disliked_brands = _brands_from_signals(
        behavior_context.brand_signals,
        like_threshold=LIKE_SIGNAL_THRESHOLD,
        click_threshold=CLICK_SIGNAL_THRESHOLD,
        view_threshold=VIEW_SIGNAL_THRESHOLD,
        dislike_threshold=DISLIKE_SIGNAL_THRESHOLD,
    )
    (
        liked_categories,
        clicked_categories,
        viewed_categories,
        disliked_categories,
    ) = _brands_from_signals(
        behavior_context.category_signals,
        like_threshold=LIKE_SIGNAL_THRESHOLD,
        click_threshold=CLICK_SIGNAL_THRESHOLD,
        view_threshold=VIEW_SIGNAL_THRESHOLD,
        dislike_threshold=DISLIKE_SIGNAL_THRESHOLD,
    )

    return BehavioralPreferenceContext(
        liked_brands=liked_brands,
        clicked_brands=clicked_brands,
        viewed_brands=viewed_brands,
        disliked_brands=disliked_brands,
        liked_categories=liked_categories,
        clicked_categories=clicked_categories,
        viewed_categories=viewed_categories,
        disliked_categories=disliked_categories,
    )


def build_candidate_product_contexts(
    recommendations: list[RecommendationResult],
) -> list[CandidateProductContext]:
    return [
        CandidateProductContext(
            product_id=item.product.id,
            title=item.product.title,
            brand=item.product.brand,
            category=item.product.category,
            subcategory=item.product.subcategory,
            gender=item.product.gender,
            price=float(item.product.price),
            currency=item.product.currency,
            rating=float(item.product.rating) if item.product.rating is not None else None,
            score=item.score,
            reasons=item.reasons,
        )
        for item in recommendations
    ]


def analyze_recommendations(
    profile: UserProfile,
    behavior_context: BehaviorContext,
    recommendations: list[RecommendationResult],
) -> AIAnalysisResponse | None:
    if not recommendations:
        return None

    request = AIAnalysisRequest(
        user_preferences=build_user_preference_context(profile),
        behavioral_preferences=build_behavioral_preference_context(behavior_context),
        candidate_products=build_candidate_product_contexts(recommendations),
    )

    provider = get_ai_provider()
    return provider.analyze_recommendations(request)


def enrich_recommendations_with_ai(
    profile: UserProfile,
    behavior_context: BehaviorContext,
    final_results: list[RecommendationResult],
    *,
    ai_candidates: list[RecommendationResult],
) -> list[RecommendationResult]:
    if not final_results:
        return final_results

    try:
        analysis = analyze_recommendations(profile, behavior_context, ai_candidates)
    except Exception:
        logger.warning("AI recommendation analysis failed; returning V2 results", exc_info=False)
        return final_results

    if analysis is None or not analysis.insights:
        return final_results

    insight_map: dict[UUID, AIInsight] = {
        insight.product_id: AIInsight(
            relevance_reason=insight.relevance_reason,
            style_reason=insight.style_reason,
            recommendation_note=insight.recommendation_note,
        )
        for insight in analysis.insights
    }

    enriched: list[RecommendationResult] = []
    for item in final_results:
        ai_insight = insight_map.get(item.product.id)
        enriched.append(
            item.model_copy(update={"ai_insight": ai_insight})
            if ai_insight is not None
            else item
        )

    return enriched
