import json
import logging
import urllib.error
import urllib.request
from typing import Any

from app.core.config import settings
from app.schemas.ai import AIAnalysisRequest, AIAnalysisResponse
from app.services.ai.base import AIProvider
from app.services.ai.prompts import (
    RECOMMENDATION_ANALYSIS_SYSTEM_PROMPT,
    RECOMMENDATION_ANALYSIS_USER_PROMPT,
)

logger = logging.getLogger(__name__)


class OpenAICompatibleProvider(AIProvider):
    """OpenAI-compatible chat completions provider."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str = "https://api.openai.com/v1",
        timeout_seconds: int = 30,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def analyze_recommendations(
        self,
        request: AIAnalysisRequest,
    ) -> AIAnalysisResponse:
        user_prompt = RECOMMENDATION_ANALYSIS_USER_PROMPT.format(
            user_preferences=request.user_preferences.model_dump_json(),
            behavioral_preferences=request.behavioral_preferences.model_dump_json(),
            candidate_products=json.dumps(
                [item.model_dump(mode="json") for item in request.candidate_products]
            ),
        )

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": RECOMMENDATION_ANALYSIS_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        }

        body = json.dumps(payload).encode("utf-8")
        http_request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                http_request,
                timeout=self.timeout_seconds,
            ) as response:
                raw_response = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            logger.warning("OpenAI-compatible provider request failed: %s", exc.__class__.__name__)
            raise

        content = self._extract_message_content(raw_response)
        parsed = json.loads(content)
        return AIAnalysisResponse.model_validate(parsed)

    @staticmethod
    def _extract_message_content(raw_response: dict[str, Any]) -> str:
        choices = raw_response.get("choices")
        if not choices:
            raise ValueError("AI response missing choices")

        message = choices[0].get("message", {})
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("AI response missing message content")

        return content


def build_openai_provider() -> OpenAICompatibleProvider:
    if not settings.AI_API_KEY:
        raise ValueError("AI_API_KEY is required when AI is enabled with the openai provider")

    model = settings.AI_MODEL or "gpt-4o-mini"
    return OpenAICompatibleProvider(
        api_key=settings.AI_API_KEY,
        model=model,
        base_url=settings.AI_BASE_URL,
        timeout_seconds=settings.AI_TIMEOUT_SECONDS,
    )
