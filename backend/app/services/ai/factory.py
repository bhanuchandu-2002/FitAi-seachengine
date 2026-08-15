import logging

from app.core.config import settings
from app.schemas.ai import AIAnalysisRequest, AIAnalysisResponse
from app.services.ai.base import AIProvider
from app.services.ai.providers.mock import MockAIProvider
from app.services.ai.providers.openai_compatible import build_openai_provider

logger = logging.getLogger(__name__)


class NoOpAIProvider(AIProvider):
    """Provider that returns no insights."""

    def analyze_recommendations(
        self,
        request: AIAnalysisRequest,
    ) -> AIAnalysisResponse:
        return AIAnalysisResponse(insights=[])


def get_ai_provider() -> AIProvider:
    if not settings.AI_ENABLED:
        return NoOpAIProvider()

    provider_name = (settings.AI_PROVIDER or "").strip().lower()

    if provider_name == "mock":
        return MockAIProvider()

    if provider_name == "openai":
        return build_openai_provider()

    logger.warning("Unknown AI provider configured: %s", settings.AI_PROVIDER)
    return NoOpAIProvider()
