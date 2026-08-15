import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select

from app.database.session import SessionLocal
from app.main import app
from app.models.affiliate_click import AffiliateClick
from app.models.product import Product
from app.services.affiliate_service import resolve_destination_url

client = TestClient(app)


def _cleanup_affiliate_clicks() -> None:
    db = SessionLocal()
    try:
        db.execute(delete(AffiliateClick))
        db.commit()
    finally:
        db.close()


def _get_any_active_product() -> Product:
    db = SessionLocal()
    try:
        product = db.scalar(
            select(Product).where(Product.is_active.is_(True)).limit(1)
        )
        if product is None:
            ingest = client.post("/api/v1/ingestion/mock")
            assert ingest.status_code == 200
            product = db.scalar(
                select(Product).where(Product.is_active.is_(True)).limit(1)
            )
        assert product is not None
        return product
    finally:
        db.close()


def _register_and_login() -> tuple[str, str]:
    email = f"affiliate-user-{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPassword123!"
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Affiliate Test User",
        },
    )
    assert register_response.status_code == 201
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    return email, token


@pytest.fixture(autouse=True)
def cleanup_affiliate_clicks():
    yield
    _cleanup_affiliate_clicks()


def test_active_product_affiliate_click_uses_affiliate_url_when_available():
    product = _get_any_active_product()
    original_affiliate_url = product.affiliate_url
    original_product_url = product.product_url

    db = SessionLocal()
    try:
        product.affiliate_url = "https://fitai.local/catalog/affiliate-test"
        db.add(product)
        db.commit()
        db.refresh(product)
    finally:
        db.close()

    response = client.post(
        f"/api/v1/affiliate/click/{product.id}",
        params={"context": "product_detail"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["product_id"] == str(product.id)
    assert payload["source"] == product.source
    assert payload["destination_url"] == "https://fitai.local/catalog/affiliate-test"
    assert payload["click_context"] == "product_detail"
    assert "click_id" in payload

    db = SessionLocal()
    try:
        product.affiliate_url = original_affiliate_url
        product.product_url = original_product_url
        db.add(product)
        db.commit()
    finally:
        db.close()


def test_product_without_affiliate_url_falls_back_to_product_url():
    product = _get_any_active_product()
    original_affiliate_url = product.affiliate_url

    db = SessionLocal()
    try:
        product.affiliate_url = None
        product.product_url = "https://fitai.local/catalog/fallback-product"
        db.add(product)
        db.commit()
        db.refresh(product)
        expected_url = resolve_destination_url(product)
    finally:
        db.close()

    response = client.post(f"/api/v1/affiliate/click/{product.id}")

    assert response.status_code == 200
    assert response.json()["destination_url"] == expected_url

    db = SessionLocal()
    try:
        product.affiliate_url = original_affiliate_url
        db.add(product)
        db.commit()
    finally:
        db.close()


def test_inactive_product_rejected():
    product = _get_any_active_product()
    product_id = product.id
    original_is_active = product.is_active

    db = SessionLocal()
    try:
        db_product = db.get(Product, product_id)
        assert db_product is not None
        db_product.is_active = False
        db.add(db_product)
        db.commit()
    finally:
        db.close()

    response = client.post(f"/api/v1/affiliate/click/{product_id}")
    assert response.status_code == 400
    assert response.json()["detail"] == "Product is not active"

    db = SessionLocal()
    try:
        db_product = db.get(Product, product_id)
        assert db_product is not None
        db_product.is_active = original_is_active
        db.add(db_product)
        db.commit()
    finally:
        db.close()


def test_unknown_product_rejected():
    response = client.post(f"/api/v1/affiliate/click/{uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"


def test_affiliate_click_stored_in_postgresql():
    product = _get_any_active_product()

    response = client.post(
        f"/api/v1/affiliate/click/{product.id}",
        params={"context": "catalog"},
    )
    assert response.status_code == 200
    click_id = response.json()["click_id"]

    db = SessionLocal()
    try:
        stored_click = db.scalar(
            select(AffiliateClick).where(AffiliateClick.id == uuid.UUID(click_id))
        )
        assert stored_click is not None
        assert stored_click.product_id == product.id
        assert stored_click.click_context.value == "catalog"
    finally:
        db.close()


def test_authenticated_user_recorded():
    product = _get_any_active_product()
    _, token = _register_and_login()
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        f"/api/v1/affiliate/click/{product.id}",
        headers=headers,
        params={"context": "recommendation"},
    )
    assert response.status_code == 200

    db = SessionLocal()
    try:
        stored_click = db.scalar(
            select(AffiliateClick).where(
                AffiliateClick.id == uuid.UUID(response.json()["click_id"])
            )
        )
        assert stored_click is not None
        assert stored_click.user_id is not None
    finally:
        db.close()


def test_anonymous_click_recorded():
    product = _get_any_active_product()

    response = client.post(f"/api/v1/affiliate/click/{product.id}")
    assert response.status_code == 200

    db = SessionLocal()
    try:
        stored_click = db.scalar(
            select(AffiliateClick).where(
                AffiliateClick.id == uuid.UUID(response.json()["click_id"])
            )
        )
        assert stored_click is not None
        assert stored_click.user_id is None
    finally:
        db.close()


def test_context_validation_rejects_invalid_value():
    product = _get_any_active_product()

    response = client.post(
        f"/api/v1/affiliate/click/{product.id}",
        params={"context": "invalid-context"},
    )

    assert response.status_code == 422


def test_destination_cannot_be_supplied_by_client():
    product = _get_any_active_product()
    product_id = product.id

    db = SessionLocal()
    try:
        db_product = db.get(Product, product_id)
        assert db_product is not None
        db_product.affiliate_url = "https://fitai.local/catalog/trusted-destination"
        db.add(db_product)
        db.commit()
    finally:
        db.close()

    response = client.post(
        f"/api/v1/affiliate/click/{product_id}",
        json={"destination_url": "https://evil.example/phish"},
    )

    assert response.status_code == 200
    assert (
        response.json()["destination_url"]
        == "https://fitai.local/catalog/trusted-destination"
    )


def test_duplicate_clicks_create_separate_events():
    product = _get_any_active_product()

    first = client.post(f"/api/v1/affiliate/click/{product.id}")
    second = client.post(f"/api/v1/affiliate/click/{product.id}")

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["click_id"] != second.json()["click_id"]

    db = SessionLocal()
    try:
        count = db.scalar(
            select(func.count())
            .select_from(AffiliateClick)
            .where(AffiliateClick.product_id == product.id)
        )
        assert count == 2
    finally:
        db.close()


def test_existing_product_interactions_still_work():
    product = _get_any_active_product()
    _, token = _register_and_login()
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        "/api/v1/interactions",
        headers=headers,
        json={"product_id": str(product.id), "interaction_type": "like"},
    )

    assert response.status_code == 201


def test_existing_recommendations_still_require_authentication():
    response = client.get("/api/v1/recommendations")
    assert response.status_code == 401


def test_affiliate_stats_available_in_debug_mode():
    product = _get_any_active_product()
    _, token = _register_and_login()
    headers = {"Authorization": f"Bearer {token}"}

    click_response = client.post(
        f"/api/v1/affiliate/click/{product.id}",
        headers=headers,
        params={"context": "product_detail"},
    )
    assert click_response.status_code == 200

    stats_response = client.get("/api/v1/affiliate/stats", headers=headers)
    assert stats_response.status_code == 200
    payload = stats_response.json()
    assert payload["total_clicks"] >= 1
    assert payload["unique_users"] >= 1
    assert isinstance(payload["clicks_by_source"], dict)
    assert isinstance(payload["clicks_by_context"], dict)
    assert isinstance(payload["top_products"], list)


def test_product_detail_api_still_works():
    product = _get_any_active_product()
    response = client.get(f"/api/v1/products/{product.id}")
    assert response.status_code == 200
    assert response.json()["id"] == str(product.id)
