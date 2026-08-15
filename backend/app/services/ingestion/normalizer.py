from typing import Any

from app.schemas.ingestion import NormalizedProduct


def _empty_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def normalize_product(product: NormalizedProduct) -> NormalizedProduct:
    """Normalize source product data before database ingestion."""
    data: dict[str, Any] = product.model_dump(mode="json")

    for field in (
        "title",
        "description",
        "brand",
        "category",
        "subcategory",
        "gender",
        "source",
        "source_product_id",
    ):
        if isinstance(data.get(field), str):
            if field in {"title", "category", "source"}:
                data[field] = data[field].strip()
            else:
                data[field] = _empty_to_none(data[field])

    if isinstance(data.get("currency"), str):
        data["currency"] = data["currency"].strip().upper()

    data["price"] = float(data["price"])

    if data.get("rating") is not None:
        data["rating"] = float(data["rating"])

    if data.get("review_count") is not None:
        data["review_count"] = int(data["review_count"])

    for url_field in ("image_url", "product_url", "affiliate_url"):
        if data.get(url_field) is not None:
            data[url_field] = str(data[url_field]).strip()

    return NormalizedProduct.model_validate(data)
