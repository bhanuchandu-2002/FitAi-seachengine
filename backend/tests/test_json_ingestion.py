import json
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select

from app.database.session import SessionLocal
from app.main import app
from app.models.product import Product
from app.services.ingestion.ingestion_service import ingest_products
from app.services.ingestion.json_adapter import DEFAULT_PRODUCTS_PATH, JSONProductAdapter
from app.services.ingestion.mock_adapter import MockProductAdapter

client = TestClient(app)
LOCAL_SOURCE = "local_catalog"


def _cleanup_local_catalog() -> None:
    db = SessionLocal()
    try:
        db.execute(delete(Product).where(Product.source == LOCAL_SOURCE))
        db.commit()
    finally:
        db.close()


def _count_local_catalog_products() -> int:
    db = SessionLocal()
    try:
        return db.scalar(
            select(func.count())
            .select_from(Product)
            .where(Product.source == LOCAL_SOURCE)
        ) or 0
    finally:
        db.close()


@pytest.fixture(autouse=True)
def cleanup_local_catalog_after_test():
    yield
    _cleanup_local_catalog()


def test_json_adapter_loads_catalog_products():
    adapter = JSONProductAdapter()
    products = adapter.fetch_products()

    assert adapter.source_name == LOCAL_SOURCE
    assert len(products) == 30
    assert all(product.source == LOCAL_SOURCE for product in products)
    assert all(product.source_product_id is not None for product in products)
    assert len({product.source_product_id for product in products}) == 30


def test_json_adapter_uses_default_products_path():
    adapter = JSONProductAdapter()
    assert adapter._file_path == DEFAULT_PRODUCTS_PATH
    assert DEFAULT_PRODUCTS_PATH.name == "products.json"


def test_json_adapter_rejects_invalid_product_record(tmp_path: Path):
    catalog_path = tmp_path / "invalid-products.json"
    catalog_path.write_text(
        json.dumps(
            [
                {
                    "title": "Bad Product",
                    "category": "tops",
                    "price": -10,
                    "product_url": "https://fitai.local/catalog/bad-001",
                    "source_product_id": "bad-001",
                }
            ]
        ),
        encoding="utf-8",
    )

    adapter = JSONProductAdapter(file_path=catalog_path)

    with pytest.raises(ValueError, match="Invalid product record at index 0"):
        adapter.fetch_products()


def test_json_adapter_rejects_non_array_catalog(tmp_path: Path):
    catalog_path = tmp_path / "invalid-catalog.json"
    catalog_path.write_text(json.dumps({"products": []}), encoding="utf-8")

    adapter = JSONProductAdapter(file_path=catalog_path)

    with pytest.raises(ValueError, match="Product catalog must be a JSON array"):
        adapter.fetch_products()


def test_first_ingestion_creates_products():
    _cleanup_local_catalog()

    adapter = JSONProductAdapter()
    products = adapter.fetch_products()
    db = SessionLocal()
    try:
        summary = ingest_products(db, products, source=adapter.source_name)
    finally:
        db.close()

    assert summary.source == LOCAL_SOURCE
    assert summary.received == 30
    assert summary.created == 30
    assert summary.updated == 0
    assert _count_local_catalog_products() == 30


def test_second_ingestion_updates_products_instead_of_duplicates():
    _cleanup_local_catalog()

    adapter = JSONProductAdapter()
    products = adapter.fetch_products()

    db = SessionLocal()
    try:
        first_summary = ingest_products(db, products, source=adapter.source_name)
        second_summary = ingest_products(db, products, source=adapter.source_name)
    finally:
        db.close()

    assert first_summary.created == 30
    assert first_summary.updated == 0
    assert second_summary.created == 0
    assert second_summary.updated == 30
    assert _count_local_catalog_products() == 30


def test_source_product_id_uniqueness_per_source():
    _cleanup_local_catalog()

    adapter = JSONProductAdapter()
    products = adapter.fetch_products()

    db = SessionLocal()
    try:
        ingest_products(db, products, source=adapter.source_name)
        duplicate_product = products[0].model_copy(
            update={"title": "Duplicate Source Product"}
        )
        summary = ingest_products(
            db,
            [duplicate_product],
            source=adapter.source_name,
        )
        count = db.scalar(
            select(func.count())
            .select_from(Product)
            .where(
                Product.source == LOCAL_SOURCE,
                Product.source_product_id == duplicate_product.source_product_id,
            )
        )
    finally:
        db.close()

    assert summary.created == 0
    assert summary.updated == 1
    assert count == 1


def test_local_ingestion_endpoint_creates_and_updates():
    _cleanup_local_catalog()

    first_response = client.post("/api/v1/ingestion/local")
    second_response = client.post("/api/v1/ingestion/local")

    assert first_response.status_code == 200
    assert first_response.json() == {
        "source": LOCAL_SOURCE,
        "received": 30,
        "created": 30,
        "updated": 0,
    }

    assert second_response.status_code == 200
    assert second_response.json() == {
        "source": LOCAL_SOURCE,
        "received": 30,
        "created": 0,
        "updated": 30,
    }


def test_mock_ingestion_still_works():
    response = client.post("/api/v1/ingestion/mock")

    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "mock"
    assert payload["received"] == 3
    assert payload["created"] + payload["updated"] == 3


def test_products_api_lists_local_catalog_products():
    _cleanup_local_catalog()
    ingest_response = client.post("/api/v1/ingestion/local")
    assert ingest_response.status_code == 200

    response = client.get(
        "/api/v1/products",
        params={"source": LOCAL_SOURCE, "page_size": 50},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 30
    assert len(payload["items"]) == 30
    assert all(item["source"] == LOCAL_SOURCE for item in payload["items"])


def test_products_api_get_by_id_after_local_ingestion():
    _cleanup_local_catalog()
    ingest_response = client.post("/api/v1/ingestion/local")
    assert ingest_response.status_code == 200

    list_response = client.get(
        "/api/v1/products",
        params={"source": LOCAL_SOURCE, "page_size": 1},
    )
    product_id = list_response.json()["items"][0]["id"]

    detail_response = client.get(f"/api/v1/products/{product_id}")

    assert detail_response.status_code == 200
    assert detail_response.json()["id"] == product_id
    assert detail_response.json()["source"] == LOCAL_SOURCE


def test_recommendations_api_still_requires_authentication():
    response = client.get("/api/v1/recommendations")
    assert response.status_code == 401


def test_recommendations_and_ai_insights_with_local_catalog(monkeypatch):
    monkeypatch.setattr("app.core.config.settings.AI_ENABLED", True)
    monkeypatch.setattr("app.core.config.settings.AI_PROVIDER", "mock")

    _cleanup_local_catalog()
    ingest_response = client.post("/api/v1/ingestion/local")
    assert ingest_response.status_code == 200

    email = f"catalog-user-{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPassword123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Catalog Test User",
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    profile_response = client.post(
        "/api/v1/profile",
        headers=headers,
        json={
            "gender": "female",
            "preferred_styles": ["casual"],
            "preferred_brands": ["UrbanThread", "LuxeLane"],
            "budget_min": 500,
            "budget_max": 5000,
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
    assert all("product" in item for item in payload["items"])
    assert all("score" in item for item in payload["items"])
    assert all("reasons" in item for item in payload["items"])

    insights = [item.get("ai_insight") for item in payload["items"] if item.get("ai_insight")]
    assert len(insights) > 0
    assert all(
        {"relevance_reason", "style_reason", "recommendation_note"} <= insight.keys()
        for insight in insights
    )

    client.delete("/api/v1/profile", headers=headers)
