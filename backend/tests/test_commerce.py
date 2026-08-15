import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_coupons_endpoint_returns_store_offers():
    response = client.get("/api/v1/coupons?store=Myntra")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] >= 1
    assert all(item["store"] == "Myntra" for item in payload["items"])


def test_offer_price_history_returns_points():
    response = client.get(
        "/api/v1/price-history/offers",
        params={
            "store": "Flipkart",
            "offer_key": "demo-shirt-1",
            "current_price": 1299,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["store"] == "Flipkart"
    assert len(payload["points"]) >= 7
    assert payload["current_price"] == 1299


def test_price_alert_requires_auth():
    response = client.post(
        "/api/v1/price-alerts",
        json={
            "store": "Myntra",
            "offer_key": "demo-1",
            "product_title": "White Shirt",
            "product_url": "https://example.com",
            "target_price": 999,
            "currency": "INR",
        },
    )
    assert response.status_code == 401


def test_price_alert_create_and_list():
    email = f"alert-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"

    register = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Alert User"},
    )
    assert register.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    create = client.post(
        "/api/v1/price-alerts",
        json={
            "store": "Ajio",
            "offer_key": "shirt-demo",
            "product_title": "White Linen Shirt",
            "product_url": "https://example.com/shirt",
            "target_price": 899,
            "currency": "INR",
        },
        headers=headers,
    )
    assert create.status_code == 201
    assert "alert set" in create.json()["message"].lower()

    listed = client.get("/api/v1/price-alerts", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
