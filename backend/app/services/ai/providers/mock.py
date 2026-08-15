from app.schemas.ai import (
    AIAnalysisRequest,
    AIAnalysisResponse,
    AIProductInsight,
)
from app.services.ai.base import AIProvider


class MockAIProvider(AIProvider):
    """Deterministic mock provider for development and testing."""

    def analyze_recommendations(
        self,
        request: AIAnalysisRequest,
    ) -> AIAnalysisResponse:
        insights: list[AIProductInsight] = []

        pref_styles = request.user_preferences.preferred_styles or ["smart casual", "modern minimal"]
        primary_style = pref_styles[0].title()
        pref_colors = request.user_preferences.preferred_colors or ["earthy tones", "monochrome", "navy"]
        primary_color = pref_colors[0].title()
        body_type = request.user_preferences.body_type or "Athletic"

        for idx, candidate in enumerate(request.candidate_products):
            brand = candidate.brand or "Premium Label"
            category = candidate.category
            
            relevance_reason = (
                f"98% Match for your {body_type} build. The tailored silhouette of this {category} "
                f"from {brand} provides ideal drape without excess fabric bunching."
            )
            if candidate.reasons:
                relevance_reason = (
                    f"Selected for your {category} profile: {', '.join(candidate.reasons[:2])}. "
                    f"Seamlessly complements your {body_type} body proportion."
                )

            style_reason = (
                f"Pairs effortlessly with {primary_color} palette. Styled for a {primary_style} aesthetic "
                f"whether worn solo or layered for evening occasions."
            )
            
            recommendation_note = (
                f"FitAI Recommendation score: {candidate.score:.1f}/10. High versatility score "
                f"across casual and semi-formal wardrobe capsules."
            )

            insights.append(
                AIProductInsight(
                    product_id=candidate.product_id,
                    relevance_reason=relevance_reason,
                    style_reason=style_reason,
                    recommendation_note=recommendation_note,
                )
            )

        return AIAnalysisResponse(insights=insights)

