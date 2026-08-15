import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database.session import SessionLocal
from app.main import app
from app.models.brand import Brand, BrandSizeEntry
from app.models.user_profile import UserProfile
from app.services.brand_size_service import seed_brand_size_data

client = TestClient(app)


def _register_and_login(*, admin: bool = False) -> tuple[str, str]:
    email = f"brand-size-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Brand Size User"},
    )
    if admin:
        db = SessionLocal()
        try:
            from sqlalchemy import update
            from app.models.user import User

            db.execute(update(User).where(User.email == email).values(is_admin=True))
            db.commit()
        finally:
            db.close()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    return email, login.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def cleanup_brand_data():
    yield
    db = SessionLocal()
    try:
        db.execute(delete(BrandSizeEntry))
        db.execute(delete(Brand))
        db.execute(delete(UserProfile))
        db.commit()
    finally:
        db.close()


def test_seed_brand_sizes_requires_admin():
    _, token = _register_and_login()
    response = client.post("/api/v1/admin/brand-sizes/seed", headers=_auth_headers(token))
    assert response.status_code == 403


def test_seed_and_list_brands():
    _, admin_token = _register_and_login(admin=True)
    seed = client.post("/api/v1/admin/brand-sizes/seed", headers=_auth_headers(admin_token))
    assert seed.status_code == 200
    payload = seed.json()
    assert payload["total_brands"] >= 50
    assert payload["total_entries"] > 0

    listed = client.get("/api/v1/brands")
    assert listed.status_code == 200
    brands = listed.json()["items"]
    assert any(item["slug"] == "zara" for item in brands)


def test_get_zara_men_tops_chart():
    _, admin_token = _register_and_login(admin=True)
    client.post("/api/v1/admin/brand-sizes/seed", headers=_auth_headers(admin_token))

    response = client.get("/api/v1/brands/zara/size-chart?gender=men&category=tops")
    assert response.status_code == 200
    payload = response.json()
    assert payload["brand"]["name"] == "Zara"
    assert payload["brand"]["fit_tendency"] == "runs_small"
    assert len(payload["entries"]) >= 4
    labels = {entry["size_label"] for entry in payload["entries"]}
    assert "M" in labels


def test_brand_aware_size_recommendation_for_zara_product():
    _, admin_token = _register_and_login(admin=True)
    client.post("/api/v1/admin/brand-sizes/seed", headers=_auth_headers(admin_token))

    _, user_token = _register_and_login()
    headers = _auth_headers(user_token)

    client.post("/api/v1/ingestion/mock")
    products = client.get("/api/v1/products?page_size=50").json()["items"]
    zara_product = next((item for item in products if (item.get("brand") or "").lower() == "zara"), None)
    if zara_product is None:
        pytest.skip("Mock catalog does not include a Zara product")

    client.post(
        "/api/v1/profile",
        json={
            "gender": "male",
            "height_cm": 178,
            "weight_kg": 74,
            "body_type": "athletic",
        },
        headers=headers,
    )

    response = client.get(
        f"/api/v1/size-recommendation/{zara_product['id']}",
        headers=headers,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["used_brand_chart"] is True
    assert payload["brand_name"] == "Zara"
    assert payload["recommended_size"]
    assert "Zara" in payload["explanation"]
