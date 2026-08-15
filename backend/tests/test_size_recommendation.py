import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database.session import SessionLocal
from app.main import app
from app.models.user_profile import UserProfile

client = TestClient(app)


def _register_and_login() -> tuple[str, str]:
    email = f"size-user-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Size User"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    return email, login.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _seed_product() -> str:
    client.post("/api/v1/ingestion/mock")
    products = client.get("/api/v1/products?page_size=1")
    return products.json()["items"][0]["id"]


@pytest.fixture(autouse=True)
def cleanup_profiles():
    yield
    db = SessionLocal()
    try:
        db.execute(delete(UserProfile))
        db.commit()
    finally:
        db.close()


def test_size_recommendation_requires_profile():
    _, token = _register_and_login()
    product_id = _seed_product()

    response = client.get(
        f"/api/v1/size-recommendation/{product_id}",
        headers=_auth_headers(token),
    )
    assert response.status_code == 400


def test_size_recommendation_returns_size_with_profile():
    _, token = _register_and_login()
    product_id = _seed_product()
    headers = _auth_headers(token)

    profile_response = client.post(
        "/api/v1/profile",
        json={
            "gender": "male",
            "height_cm": 175,
            "weight_kg": 72,
            "body_type": "athletic",
        },
        headers=headers,
    )
    assert profile_response.status_code == 201

    response = client.get(
        f"/api/v1/size-recommendation/{product_id}",
        headers=headers,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["product_id"] == product_id
    assert payload["recommended_size"]
    assert 0 < payload["confidence_score"] <= 100
    assert "height" in payload["explanation"].lower()


def test_size_recommendation_uses_preferred_size():
    _, token = _register_and_login()
    product_id = _seed_product()
    headers = _auth_headers(token)

    profile_response = client.post(
        "/api/v1/profile",
        json={
            "gender": "male",
            "height_cm": 175,
            "weight_kg": 72,
            "body_type": "athletic",
            "preferred_size": "L",
        },
        headers=headers,
    )
    assert profile_response.status_code == 201

    response = client.get(
        f"/api/v1/size-recommendation/{product_id}",
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["recommended_size"] == "L"
