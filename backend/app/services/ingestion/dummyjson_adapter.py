import json
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from app.core.config import settings
from app.schemas.ingestion import NormalizedProduct
from app.services.ingestion.base import ProductSourceAdapter

FASHION_CATEGORIES: tuple[str, ...] = (
    "mens-shirts",
    "mens-shoes",
    "tops",
    "womens-dresses",
    "womens-shoes",
    "womens-bags",
    "womens-jewellery",
    "womens-watches",
)

TARGET_PRODUCT_COUNT = 50
DEV_INR_EXCHANGE_RATE = 83.0
DEFAULT_USER_AGENT = "FitAI/0.1 (development product ingestion)"

CATEGORY_MAP: dict[str, tuple[str, str | None]] = {
    "mens-shirts": ("tops", "shirts"),
    "mens-shoes": ("footwear", "shoes"),
    "tops": ("tops", None),
    "womens-dresses": ("dresses", None),
    "womens-shoes": ("footwear", "shoes"),
    "womens-bags": ("accessories", "bags"),
    "womens-jewellery": ("accessories", "jewellery"),
    "womens-watches": ("accessories", "watches"),
}


class DummyJSONFetchError(Exception):
    """Base error for DummyJSON adapter failures."""


class DummyJSONNetworkError(DummyJSONFetchError):
    """Raised when DummyJSON cannot be reached."""


class DummyJSONTimeoutError(DummyJSONFetchError):
    """Raised when a DummyJSON request times out."""


class DummyJSONInvalidResponseError(DummyJSONFetchError):
    """Raised when DummyJSON returns an unexpected payload."""


def normalize_fashion_category(category_slug: str) -> tuple[str, str | None]:
    """Map a DummyJSON category slug to FitAI category and subcategory."""
    normalized_slug = category_slug.strip().lower()
    return CATEGORY_MAP.get(normalized_slug, ("accessories", normalized_slug.replace("-", " ")))


def infer_gender(category_slug: str) -> str:
    """Infer gender from DummyJSON category naming when unambiguous."""
    normalized_slug = category_slug.strip().lower()
    if normalized_slug.startswith("mens-"):
        return "male"
    if normalized_slug.startswith("womens-"):
        return "female"
    return "unisex"


def _empty_to_none(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    stripped = value.strip()
    return stripped or None


def _to_dev_inr_price(price: Any) -> float:
    return round(float(price) * DEV_INR_EXCHANGE_RATE, 2)


def _review_count_from_record(record: dict[str, Any]) -> int:
    reviews = record.get("reviews")
    if isinstance(reviews, list):
        return len(reviews)
    return 0


def _image_url_from_record(record: dict[str, Any]) -> str | None:
    thumbnail = _empty_to_none(record.get("thumbnail"))
    if thumbnail:
        return thumbnail

    images = record.get("images")
    if isinstance(images, list) and images:
        first_image = _empty_to_none(images[0])
        if first_image:
            return first_image

    return None


def map_dummyjson_product(
    record: dict[str, Any],
    *,
    source: str = "dummyjson",
    base_url: str = "https://dummyjson.com",
) -> NormalizedProduct:
    """Convert a single DummyJSON product record into a NormalizedProduct."""
    product_id = record.get("id")
    if product_id is None:
        raise ValueError("DummyJSON product record is missing id.")

    category_slug = str(record.get("category") or "").strip().lower()
    category, subcategory = normalize_fashion_category(category_slug)

    title = _empty_to_none(record.get("title"))
    if not title:
        raise ValueError("DummyJSON product record is missing title.")

    image_url = _image_url_from_record(record)
    if image_url is None:
        raise ValueError("DummyJSON product record is missing image URL.")

    product_url = f"{base_url.rstrip('/')}/products/{product_id}"

    return NormalizedProduct(
        title=title,
        description=_empty_to_none(record.get("description")),
        brand=_empty_to_none(record.get("brand")),
        category=category,
        subcategory=subcategory,
        gender=infer_gender(category_slug),
        price=_to_dev_inr_price(record.get("price", 0)),
        currency="INR",
        rating=float(record["rating"]) if record.get("rating") is not None else None,
        review_count=_review_count_from_record(record),
        image_url=image_url,
        product_url=product_url,
        affiliate_url=None,
        source=source,
        source_product_id=str(product_id),
        is_active=True,
    )


class DummyJSONProductAdapter(ProductSourceAdapter):
    """Development-only adapter that fetches fashion products from DummyJSON."""

    def __init__(
        self,
        base_url: str | None = None,
        timeout_seconds: int | None = None,
        fetch_json: Callable[[str], dict[str, Any]] | None = None,
        target_count: int = TARGET_PRODUCT_COUNT,
    ) -> None:
        self._base_url = (base_url or settings.DUMMYJSON_BASE_URL).rstrip("/")
        self._timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else settings.AI_TIMEOUT_SECONDS
        )
        self._fetch_json = fetch_json or self._default_fetch_json
        self._target_count = target_count

    @property
    def source_name(self) -> str:
        return "dummyjson"

    def fetch_products(self) -> list[NormalizedProduct]:
        records_by_id: dict[int, dict[str, Any]] = {}

        for category in FASHION_CATEGORIES:
            if len(records_by_id) >= self._target_count:
                break

            url = f"{self._base_url}/products/category/{category}?limit=100"
            payload = self._fetch_json(url)
            products = payload.get("products")

            if not isinstance(products, list):
                raise DummyJSONInvalidResponseError(
                    f"DummyJSON category response for '{category}' did not include a products list."
                )

            for record in products:
                if not isinstance(record, dict):
                    continue
                product_id = record.get("id")
                if product_id is None:
                    continue
                records_by_id[int(product_id)] = record
                if len(records_by_id) >= self._target_count:
                    break

        if not records_by_id:
            raise ValueError("No fashion products were returned from DummyJSON.")

        products: list[NormalizedProduct] = []
        validation_errors: list[str] = []

        for product_id in sorted(records_by_id):
            record = records_by_id[product_id]
            try:
                products.append(
                    map_dummyjson_product(
                        record,
                        source=self.source_name,
                        base_url=self._base_url,
                    )
                )
            except (ValidationError, ValueError, TypeError) as exc:
                validation_errors.append(f"product id {product_id}: {exc}")

        if not products:
            detail = validation_errors[0] if validation_errors else "unknown validation error"
            raise ValueError(f"No valid DummyJSON products could be normalized: {detail}")

        return products

    def _default_fetch_json(self, url: str) -> dict[str, Any]:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": DEFAULT_USER_AGENT, "Accept": "application/json"},
        )

        try:
            with urllib.request.urlopen(request, timeout=self._timeout_seconds) as response:
                raw_body = response.read().decode("utf-8")
        except TimeoutError as exc:
            raise DummyJSONTimeoutError(
                "Timed out while fetching products from DummyJSON."
            ) from exc
        except urllib.error.HTTPError as exc:
            raise DummyJSONNetworkError(
                f"DummyJSON request failed with HTTP status {exc.code}."
            ) from exc
        except urllib.error.URLError as exc:
            raise DummyJSONNetworkError(
                "Unable to reach DummyJSON. Check network connectivity."
            ) from exc

        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise DummyJSONInvalidResponseError(
                "DummyJSON returned a response that was not valid JSON."
            ) from exc

        if not isinstance(payload, dict):
            raise DummyJSONInvalidResponseError(
                "DummyJSON response must be a JSON object."
            )

        return payload
