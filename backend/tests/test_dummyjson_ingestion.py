import uuid
from typing import Any
from urllib.error import HTTPError

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select

from app.database.session import SessionLocal
from app.main import app
from app.models.product import Product
from app.services.ingestion.dummyjson_adapter import (
    DummyJSONInvalidResponseError,
    DummyJSONNetworkError,
    DummyJSONProductAdapter,
    DummyJSONTimeoutError,
    infer_gender,
    map_dummyjson_product,
    normalize_fashion_category,
)
from app.services.ingestion.ingestion_service import ingest_products

client = TestClient(app)
DUMMYJSON_SOURCE = "dummyjson"


def _sample_dummyjson_product(
    product_id: int,
    *,
    category: str = "mens-shirts",
    brand: str | None = "Fashion Trends",
    title: str | None = None,
) -> dict[str, Any]:
    return {
        "id": product_id,
        "title": title or f"Sample Product {product_id}",
        "description": f"Development sample product {product_id}.",
        "category": category,
        "price": 29.99,
        "rating": 4.2,
        "brand": brand,
        "thumbnail": f"https://cdn.dummyjson.com/product-images/{category}/sample/thumbnail.webp",
        "images": [
            f"https://cdn.dummyjson.com/product-images/{category}/sample/1.webp",
        ],
        "reviews": [
            {"rating": 5, "comment": "Great"},
            {"rating": 4, "comment": "Good"},
        ],
    }


def _category_payload(category: str, product_ids: list[int]) -> dict[str, Any]:
    return {
        "products": [
            _sample_dummyjson_product(product_id, category=category)
            for product_id in product_ids
        ],
        "total": len(product_ids),
        "skip": 0,
        "limit": 100,
    }


def _mock_fetch_json_factory(
    category_products: dict[str, list[int]] | None = None,
) -> Any:
    category_products = category_products or {
        "mens-shirts": [1, 2, 3, 4, 5],
        "mens-shoes": [6, 7, 8, 9, 10],
        "tops": [11, 12, 13, 14, 15],
        "womens-dresses": [16, 17, 18, 19, 20],
        "womens-shoes": [21, 22, 23, 24, 25],
        "womens-bags": [26, 27, 28, 29, 30],
        "womens-jewellery": [31, 32, 33, 34, 35],
        "womens-watches": [36, 37, 38, 39, 40],
    }

    def _mock_fetch_json(url: str) -> dict[str, Any]:
        for category, product_ids in category_products.items():
            if f"/products/category/{category}" in url:
                return _category_payload(category, product_ids)
        raise AssertionError(f"Unexpected DummyJSON URL requested in test: {url}")

    return _mock_fetch_json


def _cleanup_dummyjson_products() -> None:
    db = SessionLocal()
    try:
        db.execute(delete(Product).where(Product.source == DUMMYJSON_SOURCE))
        db.commit()
    finally:
        db.close()


def _count_dummyjson_products() -> int:
    db = SessionLocal()
    try:
        return db.scalar(
            select(func.count())
            .select_from(Product)
            .where(Product.source == DUMMYJSON_SOURCE)
        ) or 0
    finally:
        db.close()


@pytest.fixture(autouse=True)
def cleanup_dummyjson_after_test():
    yield
    _cleanup_dummyjson_products()


def test_dummyjson_adapter_parses_mocked_category_responses():
    adapter = DummyJSONProductAdapter(fetch_json=_mock_fetch_json_factory())

    products = adapter.fetch_products()

    assert adapter.source_name == DUMMYJSON_SOURCE
    assert len(products) == 40
    assert all(product.source == DUMMYJSON_SOURCE for product in products)
    assert all(product.source_product_id is not None for product in products)


def test_map_dummyjson_product_normalizes_fields():
    record = _sample_dummyjson_product(83, category="mens-shirts")

    product = map_dummyjson_product(record)

    assert product.source == "dummyjson"
    assert product.source_product_id == "83"
    assert product.title == "Sample Product 83"
    assert product.category == "tops"
    assert product.subcategory == "shirts"
    assert product.gender == "male"
    assert product.currency == "INR"
    assert product.price == round(29.99 * 83, 2)
    assert product.rating == 4.2
    assert product.review_count == 2
    assert str(product.image_url).endswith("thumbnail.webp")
    assert str(product.product_url) == "https://dummyjson.com/products/83"
    assert product.affiliate_url is None
    assert product.is_active is True


def test_map_dummyjson_product_handles_missing_brand():
    record = _sample_dummyjson_product(90, category="tops", brand=None)

    product = map_dummyjson_product(record)

    assert product.brand is None
    assert product.gender == "unisex"


def test_normalize_fashion_category_mapping():
    assert normalize_fashion_category("mens-shirts") == ("tops", "shirts")
    assert normalize_fashion_category("womens-dresses") == ("dresses", None)
    assert normalize_fashion_category("womens-bags") == ("accessories", "bags")
    assert normalize_fashion_category("unknown-category") == (
        "accessories",
        "unknown category",
    )


def test_infer_gender_from_category_slug():
    assert infer_gender("mens-shirts") == "male"
    assert infer_gender("womens-shoes") == "female"
    assert infer_gender("tops") == "unisex"


def test_first_ingestion_creates_dummyjson_products():
    _cleanup_dummyjson_products()
    adapter = DummyJSONProductAdapter(fetch_json=_mock_fetch_json_factory())
    products = adapter.fetch_products()

    db = SessionLocal()
    try:
        summary = ingest_products(db, products, source=adapter.source_name)
    finally:
        db.close()

    assert summary.source == DUMMYJSON_SOURCE
    assert summary.received == 40
    assert summary.created == 40
    assert summary.updated == 0
    assert _count_dummyjson_products() == 40


def test_second_ingestion_updates_dummyjson_products_without_duplicates():
    _cleanup_dummyjson_products()
    adapter = DummyJSONProductAdapter(fetch_json=_mock_fetch_json_factory())
    products = adapter.fetch_products()

    db = SessionLocal()
    try:
        first_summary = ingest_products(db, products, source=adapter.source_name)
        second_summary = ingest_products(db, products, source=adapter.source_name)
    finally:
        db.close()

    assert first_summary.created == 40
    assert first_summary.updated == 0
    assert second_summary.created == 0
    assert second_summary.updated == 40
    assert _count_dummyjson_products() == 40


def test_source_product_id_is_preserved_for_dummyjson_products():
    adapter = DummyJSONProductAdapter(fetch_json=_mock_fetch_json_factory())
    products = adapter.fetch_products()

    assert {product.source_product_id for product in products} == {
        str(product_id) for product_id in range(1, 41)
    }


def test_dummyjson_ingestion_endpoint_creates_and_updates_with_mocked_api():
    _cleanup_dummyjson_products()

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(
            "app.api.ingestion.DummyJSONProductAdapter",
            lambda: DummyJSONProductAdapter(fetch_json=_mock_fetch_json_factory()),
        )

        first_response = client.post("/api/v1/ingestion/dummyjson")
        second_response = client.post("/api/v1/ingestion/dummyjson")

    assert first_response.status_code == 200
    assert first_response.json() == {
        "source": DUMMYJSON_SOURCE,
        "received": 40,
        "created": 40,
        "updated": 0,
    }

    assert second_response.status_code == 200
    assert second_response.json() == {
        "source": DUMMYJSON_SOURCE,
        "received": 40,
        "created": 0,
        "updated": 40,
    }


def test_dummyjson_endpoint_handles_network_errors():
    def _raise_network_error(_url: str) -> dict[str, Any]:
        raise DummyJSONNetworkError("Unable to reach DummyJSON.")

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(
            "app.api.ingestion.DummyJSONProductAdapter",
            lambda: DummyJSONProductAdapter(fetch_json=_raise_network_error),
        )
        response = client.post("/api/v1/ingestion/dummyjson")

    assert response.status_code == 502
    assert "Unable to reach DummyJSON" in response.json()["detail"]


def test_dummyjson_endpoint_handles_invalid_json_response():
    def _raise_invalid_response(_url: str) -> dict[str, Any]:
        raise DummyJSONInvalidResponseError("DummyJSON returned invalid JSON.")

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(
            "app.api.ingestion.DummyJSONProductAdapter",
            lambda: DummyJSONProductAdapter(fetch_json=_raise_invalid_response),
        )
        response = client.post("/api/v1/ingestion/dummyjson")

    assert response.status_code == 502
    assert "invalid JSON" in response.json()["detail"]


def test_dummyjson_endpoint_handles_timeout():
    def _raise_timeout(_url: str) -> dict[str, Any]:
        raise DummyJSONTimeoutError("Timed out while fetching products from DummyJSON.")

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(
            "app.api.ingestion.DummyJSONProductAdapter",
            lambda: DummyJSONProductAdapter(fetch_json=_raise_timeout),
        )
        response = client.post("/api/v1/ingestion/dummyjson")

    assert response.status_code == 504


def test_dummyjson_adapter_default_fetch_json_handles_http_error(monkeypatch):
    def _raise_http_error(_request, timeout):
        raise HTTPError(
            url="https://dummyjson.com/products/category/mens-shirts?limit=100",
            code=500,
            msg="Internal Server Error",
            hdrs=None,
            fp=None,
        )

    monkeypatch.setattr("urllib.request.urlopen", _raise_http_error)

    adapter = DummyJSONProductAdapter()

    with pytest.raises(DummyJSONNetworkError, match="HTTP status 500"):
        adapter.fetch_products()


def test_dummyjson_adapter_default_fetch_json_handles_invalid_json(monkeypatch):
    class _FakeResponse:
        def read(self):
            return b"not-json"

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: _FakeResponse())

    adapter = DummyJSONProductAdapter()

    with pytest.raises(DummyJSONInvalidResponseError, match="not valid JSON"):
        adapter.fetch_products()


def test_mock_ingestion_still_works_with_dummyjson_tests_present():
    response = client.post("/api/v1/ingestion/mock")

    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "mock"
    assert payload["received"] == 3


def test_local_ingestion_still_works_with_dummyjson_tests_present():
    response = client.post("/api/v1/ingestion/local")

    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "local_catalog"
    assert payload["received"] == 30


def test_products_api_lists_dummyjson_products_after_ingestion():
    _cleanup_dummyjson_products()

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(
            "app.api.ingestion.DummyJSONProductAdapter",
            lambda: DummyJSONProductAdapter(fetch_json=_mock_fetch_json_factory()),
        )
        ingest_response = client.post("/api/v1/ingestion/dummyjson")

    assert ingest_response.status_code == 200

    response = client.get(
        "/api/v1/products",
        params={"source": DUMMYJSON_SOURCE, "page_size": 50},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 40
    assert len(payload["items"]) == 40
    assert all(item["source"] == DUMMYJSON_SOURCE for item in payload["items"])


def test_recommendations_and_ai_insights_still_work_with_dummyjson_catalog(monkeypatch):
    monkeypatch.setattr("app.core.config.settings.AI_ENABLED", True)
    monkeypatch.setattr("app.core.config.settings.AI_PROVIDER", "mock")

    _cleanup_dummyjson_products()
    with pytest.MonkeyPatch.context() as api_monkeypatch:
        api_monkeypatch.setattr(
            "app.api.ingestion.DummyJSONProductAdapter",
            lambda: DummyJSONProductAdapter(fetch_json=_mock_fetch_json_factory()),
        )
        ingest_response = client.post("/api/v1/ingestion/dummyjson")
    assert ingest_response.status_code == 200

    email = f"dummyjson-user-{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPassword123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "DummyJSON Test User",
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}

    profile_response = client.post(
        "/api/v1/profile",
        headers=headers,
        json={
            "gender": "female",
            "preferred_styles": ["casual"],
            "preferred_brands": ["Fashion Trends"],
            "budget_min": 500,
            "budget_max": 10000,
        },
    )
    assert profile_response.status_code == 201

    recommendations_response = client.get(
        "/api/v1/recommendations",
        headers=headers,
        params={"limit": 5},
    )
    assert recommendations_response.status_code == 200

    payload = recommendations_response.json()
    assert len(payload["items"]) > 0

    insights = [item.get("ai_insight") for item in payload["items"] if item.get("ai_insight")]
    assert len(insights) > 0

    client.delete("/api/v1/profile", headers=headers)


def test_affiliate_click_works_for_dummyjson_product():
    _cleanup_dummyjson_products()

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(
            "app.api.ingestion.DummyJSONProductAdapter",
            lambda: DummyJSONProductAdapter(fetch_json=_mock_fetch_json_factory()),
        )
        ingest_response = client.post("/api/v1/ingestion/dummyjson")
    assert ingest_response.status_code == 200

    list_response = client.get(
        "/api/v1/products",
        params={"source": DUMMYJSON_SOURCE, "page_size": 1},
    )
    product_id = list_response.json()["items"][0]["id"]

    click_response = client.post(
        f"/api/v1/affiliate/click/{product_id}",
        json={"context": "catalog"},
    )

    assert click_response.status_code == 200
    payload = click_response.json()
    assert payload["product_id"] == product_id
    assert payload["destination_url"].startswith("https://dummyjson.com/products/")


def test_integration_style_ingestion_with_mocked_api_payload():
    """End-to-end ingestion path using a realistic mocked DummyJSON payload."""
    realistic_record = {
        "id": 83,
        "title": "Blue & Black Check Shirt",
        "description": "A stylish development sample shirt from DummyJSON.",
        "category": "mens-shirts",
        "price": 29.99,
        "rating": 3.64,
        "brand": "Fashion Trends",
        "thumbnail": "https://cdn.dummyjson.com/product-images/mens-shirts/blue/thumbnail.webp",
        "images": [
            "https://cdn.dummyjson.com/product-images/mens-shirts/blue/1.webp",
        ],
        "reviews": [{"rating": 5}, {"rating": 4}, {"rating": 3}],
    }
    payload = {
        "products": [realistic_record],
        "total": 1,
        "skip": 0,
        "limit": 100,
    }

    def _single_category_fetch(url: str) -> dict[str, Any]:
        if "/products/category/mens-shirts" in url:
            return payload
        return {"products": [], "total": 0, "skip": 0, "limit": 100}

    _cleanup_dummyjson_products()
    adapter = DummyJSONProductAdapter(
        fetch_json=_single_category_fetch,
        target_count=1,
    )
    products = adapter.fetch_products()

    db = SessionLocal()
    try:
        summary = ingest_products(db, products, source=adapter.source_name)
        stored = db.scalar(
            select(Product).where(
                Product.source == DUMMYJSON_SOURCE,
                Product.source_product_id == "83",
            )
        )
    finally:
        db.close()

    assert summary.received == 1
    assert summary.created == 1
    assert stored is not None
    assert stored.title == "Blue & Black Check Shirt"
    assert stored.brand == "Fashion Trends"
    assert stored.review_count == 3
    assert str(stored.product_url).endswith("/83")
