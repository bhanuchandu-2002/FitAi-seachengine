import uuid
from datetime import datetime, timezone

import pytest

from app.core.config import settings
from app.models.user_profile import UserProfile
from app.schemas.ai import (
    AIAnalysisRequest,
    AIAnalysisResponse,
    AIProductInsight,
    BehavioralPreferenceContext,
    CandidateProductContext,
    UserPreferenceContext,
)
from app.schemas.product import ProductResponse
from app.schemas.recommendation import RecommendationResult
from app.services.ai.ai_service import (
    build_behavioral_preference_context,
    build_candidate_product_contexts,
    build_user_preference_context,
    enrich_recommendations_with_ai,
)
from app.services.ai.base import AIProvider
from app.services.ai.factory import get_ai_provider
from app.services.ai.providers.mock import MockAIProvider
from app.services.recommendation.behavior_scoring import BehaviorContext


def _profile() -> UserProfile:
    return UserProfile(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        gender="female",
        preferred_styles=["casual"],
        preferred_brands=["MockBrand"],
        budget_min=1000,
        budget_max=5000,
    )


def _product_response(**overrides) -> ProductResponse:
    defaults = {
        "id": uuid.uuid4(),
        "title": "Mock Casual Shirt",
        "description": "A development mock casual shirt.",
        "brand": "MockBrand",
        "category": "tops",
        "subcategory": "shirts",
        "gender": "male",
        "price": 1299.0,
        "currency": "INR",
        "rating": 4.1,
        "review_count": 12,
        "image_url": "https://placehold.co/400x500/f5f5f4/44403c?text=Mock+Shirt",
        "product_url": "https://example.com/mock/products/shirt",
        "affiliate_url": "https://example.com/mock/affiliate/shirt",
        "source": "mock",
        "source_product_id": "mock-001",
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    defaults.update(overrides)
    return ProductResponse(**defaults)


def _recommendation(**product_overrides) -> RecommendationResult:
    return RecommendationResult(
        product=_product_response(**product_overrides),
        score=88.5,
        reasons=["Within your budget", "Matches your preferred brand"],
    )


def test_ai_disabled_uses_noop_provider(monkeypatch):
    monkeypatch.setattr(settings, "AI_ENABLED", False)
    provider = get_ai_provider()
    response = provider.analyze_recommendations(
        AIAnalysisRequest(
            user_preferences=UserPreferenceContext(),
            behavioral_preferences=BehavioralPreferenceContext(),
            candidate_products=[],
        )
    )
    assert response.insights == []


def test_mock_provider_returns_deterministic_insights():
    provider = MockAIProvider()
    candidate = CandidateProductContext(
        product_id=uuid.uuid4(),
        title="Mock Casual Shirt",
        brand="MockBrand",
        category="tops",
        price=1299.0,
        currency="INR",
        score=90.0,
        reasons=["Within your budget"],
    )
    response = provider.analyze_recommendations(
        AIAnalysisRequest(
            user_preferences=UserPreferenceContext(preferred_styles=["casual"]),
            behavioral_preferences=BehavioralPreferenceContext(),
            candidate_products=[candidate],
        )
    )

    assert len(response.insights) == 1
    assert response.insights[0].product_id == candidate.product_id
    assert "tops" in response.insights[0].relevance_reason


def test_enrich_recommendations_with_ai_adds_optional_insight(monkeypatch):
    monkeypatch.setattr(settings, "AI_ENABLED", True)
    monkeypatch.setattr(settings, "AI_PROVIDER", "mock")

    recommendation = _recommendation()
    enriched = enrich_recommendations_with_ai(
        _profile(),
        BehaviorContext(has_interactions=False),
        [recommendation],
        ai_candidates=[recommendation],
    )

    assert enriched[0].score == recommendation.score
    assert enriched[0].reasons == recommendation.reasons
    assert enriched[0].ai_insight is not None
    assert enriched[0].ai_insight.relevance_reason


class FailingProvider(AIProvider):
    def analyze_recommendations(self, request: AIAnalysisRequest) -> AIAnalysisResponse:
        raise RuntimeError("provider unavailable")


def test_ai_failure_falls_back_to_v2_results(monkeypatch):
    monkeypatch.setattr(
        "app.services.ai.ai_service.get_ai_provider",
        lambda: FailingProvider(),
    )

    recommendation = _recommendation()
    enriched = enrich_recommendations_with_ai(
        _profile(),
        BehaviorContext(has_interactions=False),
        [recommendation],
        ai_candidates=[recommendation],
    )

    assert enriched == [recommendation]
    assert enriched[0].ai_insight is None


class InvalidProvider(AIProvider):
    def analyze_recommendations(self, request: AIAnalysisRequest) -> AIAnalysisResponse:
        raise ValueError("invalid ai response")


def test_invalid_ai_response_falls_back(monkeypatch):
    monkeypatch.setattr(
        "app.services.ai.ai_service.get_ai_provider",
        lambda: InvalidProvider(),
    )

    recommendation = _recommendation()
    enriched = enrich_recommendations_with_ai(
        _profile(),
        BehaviorContext(has_interactions=False),
        [recommendation],
        ai_candidates=[recommendation],
    )

    assert enriched[0].ai_insight is None


def test_candidate_limit_controls_batch_size(monkeypatch):
    monkeypatch.setattr(settings, "AI_CANDIDATE_LIMIT", 2)

    recommendations = [_recommendation() for _ in range(5)]
    limited_candidates = recommendations[: settings.AI_CANDIDATE_LIMIT]

    captured: dict[str, int] = {}

    class CaptureProvider(MockAIProvider):
        def analyze_recommendations(self, request: AIAnalysisRequest) -> AIAnalysisResponse:
            captured["count"] = len(request.candidate_products)
            return super().analyze_recommendations(request)

    monkeypatch.setattr(
        "app.services.ai.ai_service.get_ai_provider",
        lambda: CaptureProvider(),
    )

    enrich_recommendations_with_ai(
        _profile(),
        BehaviorContext(has_interactions=False),
        recommendations[:3],
        ai_candidates=limited_candidates,
    )

    assert captured["count"] == 2


def test_security_context_excludes_sensitive_fields():
    profile = _profile()
    preference_context = build_user_preference_context(profile)
    payload = preference_context.model_dump_json()

    for forbidden in ("password", "password_hash", "jwt", "secret", "token", "email"):
        assert forbidden not in payload.lower()

    candidates = build_candidate_product_contexts([_recommendation()])
    candidate_payload = candidates[0].model_dump_json()
    for forbidden in ("password", "jwt", "secret", "token"):
        assert forbidden not in candidate_payload.lower()


def test_behavior_context_summary_is_structured():
    context = build_behavioral_preference_context(BehaviorContext(has_interactions=False))
    assert context.liked_brands == []


def test_recommendation_schema_backward_compatible():
    result = _recommendation()
    dumped = result.model_dump()
    assert "product" in dumped
    assert "score" in dumped
    assert "reasons" in dumped
    assert dumped["ai_insight"] is None
