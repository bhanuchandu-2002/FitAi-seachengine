from abc import ABC, abstractmethod

from app.schemas.ai import (
    AIAnalysisRequest,
    AIAnalysisResponse,
)


class AIProvider(ABC):
    """Abstract interface for AI recommendation analysis providers."""

    @abstractmethod
    def analyze_recommendations(
        self,
        request: AIAnalysisRequest,
    ) -> AIAnalysisResponse:
        """Analyze candidate products and return structured recommendation insights."""
