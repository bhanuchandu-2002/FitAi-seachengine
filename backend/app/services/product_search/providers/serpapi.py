import json
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from app.core.config import settings
from app.services.product_search.base import ProductSearchProvider
from app.services.product_search.schemas import ProductSearchResult

SERPAPI_BASE_URL = "https://serpapi.com/search.json"
DEFAULT_USER_AGENT = "FitAI/0.1 (product search)"
SERPAPI_GOOGLE_GL = "in"
SERPAPI_GOOGLE_HL = "en"

_CURRENCY_SYMBOLS = {
    "$": "USD",
    "€": "EUR",
    "£": "GBP",
    "₹": "INR",
    "¥": "JPY",
}


class ProductSearchError(Exception):
    """Base error for product search provider failures."""


class ProductSearchConfigurationError(ProductSearchError):
    """Raised when the provider is selected but not configured."""


class ProductSearchNetworkError(ProductSearchError):
    """Raised when the provider cannot be reached."""


class ProductSearchTimeoutError(ProductSearchError):
    """Raised when a provider request times out."""


class ProductSearchInvalidResponseError(ProductSearchError):
    """Raised when the provider returns an unexpected payload."""


def _empty_to_none(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    stripped = value.strip()
    return stripped or None


def _parse_currency(record: dict[str, Any]) -> str | None:
    alternative_price = record.get("alternative_price")
    if isinstance(alternative_price, dict):
        currency = _empty_to_none(alternative_price.get("currency"))
        if currency:
            return currency.upper()

    price_text = _empty_to_none(record.get("price"))
    if price_text:
        for symbol, currency_code in _CURRENCY_SYMBOLS.items():
            if symbol in price_text:
                return currency_code

    return None


def _parse_price(record: dict[str, Any]) -> float | None:
    extracted_price = record.get("extracted_price")
    if extracted_price is not None:
        try:
            return float(extracted_price)
        except (TypeError, ValueError):
            return None
    return None


def _parse_rating(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_review_count(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _external_id_from_record(record: dict[str, Any], product_url: str) -> str:
    product_id = record.get("product_id")
    if product_id is not None and str(product_id).strip():
        return str(product_id).strip()

    immersive_token = record.get("immersive_product_page_token")
    if immersive_token is not None and str(immersive_token).strip():
        return str(immersive_token).strip()

    return str(abs(hash(product_url)))


def _product_url_from_record(record: dict[str, Any]) -> str | None:
    for field in ("product_link", "link"):
        value = _empty_to_none(record.get(field))
        if value:
            return value
    return None


def _brand_from_record(record: dict[str, Any]) -> str | None:
    brand = _empty_to_none(record.get("brand"))
    if brand:
        return brand

    extensions = record.get("extensions")
    if not isinstance(extensions, list):
        return None

    for extension in extensions:
        if not isinstance(extension, str):
            continue
        match = re.match(r"^brand:\s*(.+)$", extension.strip(), flags=re.IGNORECASE)
        if match:
            return match.group(1).strip() or None

    return None


def map_serpapi_shopping_result(record: dict[str, Any]) -> ProductSearchResult:
    """Convert a SerpAPI shopping result record into a ProductSearchResult."""
    title = _empty_to_none(record.get("title"))
    if not title:
        raise ValueError("SerpAPI shopping result is missing title.")

    product_url = _product_url_from_record(record)
    if not product_url:
        raise ValueError("SerpAPI shopping result is missing product URL.")

    image_url = _empty_to_none(record.get("thumbnail"))
    seller = _empty_to_none(record.get("source"))

    return ProductSearchResult(
        external_id=_external_id_from_record(record, product_url),
        title=title,
        description=_empty_to_none(record.get("snippet")),
        brand=_brand_from_record(record),
        category=None,
        price=_parse_price(record),
        currency=_parse_currency(record),
        rating=_parse_rating(record.get("rating")),
        review_count=_parse_review_count(record.get("reviews")),
        image_url=image_url,
        product_url=product_url,
        seller=seller,
        source=seller or "serpapi",
    )


def _validate_serpapi_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    error_message = payload.get("error")
    if isinstance(error_message, str) and error_message.strip():
        raise ProductSearchInvalidResponseError(error_message.strip())

    shopping_results = payload.get("shopping_results")
    if shopping_results is None:
        raise ProductSearchInvalidResponseError(
            "SerpAPI response did not include shopping_results."
        )
    if not isinstance(shopping_results, list):
        raise ProductSearchInvalidResponseError(
            "SerpAPI shopping_results must be a list."
        )

    return shopping_results


class SerpAPIProductSearchProvider(ProductSearchProvider):
    """Search external products using SerpAPI Google Shopping results."""

    def __init__(
        self,
        api_key: str | None = None,
        timeout_seconds: int | None = None,
        fetch_json: Callable[[str], dict[str, Any]] | None = None,
    ) -> None:
        resolved_api_key = api_key if api_key is not None else settings.SERPAPI_API_KEY
        self._api_key = resolved_api_key.strip() if resolved_api_key else ""
        self._timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else settings.PRODUCT_SEARCH_TIMEOUT_SECONDS
        )
        self._fetch_json = fetch_json or self._default_fetch_json

    @property
    def provider_name(self) -> str:
        return "serpapi"

    def search_products(
        self,
        query: str,
        limit: int = 20,
    ) -> list[ProductSearchResult]:
        if not self._api_key:
            raise ProductSearchConfigurationError(
                "SerpAPI product search is not configured."
            )

        url = self._build_search_url(query=query, limit=limit)
        payload = self._fetch_json(url)
        shopping_results = _validate_serpapi_payload(payload)

        items: list[ProductSearchResult] = []
        for record in shopping_results:
            if not isinstance(record, dict):
                continue
            if len(items) >= limit:
                break
            try:
                items.append(map_serpapi_shopping_result(record))
            except (ValidationError, ValueError, TypeError):
                continue

        return items

    def _build_search_url(self, *, query: str, limit: int) -> str:
        params = {
            "engine": "google_shopping",
            "q": query,
            "api_key": self._api_key,
            "num": limit,
            "gl": SERPAPI_GOOGLE_GL,
            "hl": SERPAPI_GOOGLE_HL,
        }
        return f"{SERPAPI_BASE_URL}?{urllib.parse.urlencode(params)}"

    def _default_fetch_json(self, url: str) -> dict[str, Any]:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": DEFAULT_USER_AGENT, "Accept": "application/json"},
        )

        try:
            with urllib.request.urlopen(request, timeout=self._timeout_seconds) as response:
                raw_body = response.read().decode("utf-8")
        except TimeoutError as exc:
            raise ProductSearchTimeoutError(
                "Timed out while fetching product search results."
            ) from exc
        except urllib.error.HTTPError as exc:
            raise ProductSearchNetworkError(
                f"SerpAPI request failed with HTTP status {exc.code}."
            ) from exc
        except urllib.error.URLError as exc:
            raise ProductSearchNetworkError(
                "Unable to reach SerpAPI. Check network connectivity."
            ) from exc

        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise ProductSearchInvalidResponseError(
                "SerpAPI returned a response that was not valid JSON."
            ) from exc

        if not isinstance(payload, dict):
            raise ProductSearchInvalidResponseError(
                "SerpAPI response must be a JSON object."
            )

        return payload
