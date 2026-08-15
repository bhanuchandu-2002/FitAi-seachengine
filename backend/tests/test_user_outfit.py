import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database.session import SessionLocal
from app.main import app
from app.models.user_outfit import UserOutfit

client = TestClient(app)


def _register_and_login() -> str:
    email = f"outfit-user-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Outfit User"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    return login.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def cleanup_outfits():
    yield
    db = SessionLocal()
    try:
        db.execute(delete(UserOutfit))
        db.commit()
    finally:
        db.close()


def test_save_and_load_user_outfit():
    token = _register_and_login()
    headers = _auth_headers(token)

    payload = {
        "items": [
            {
                "external_id": "shirt-1",
                "title": "White Shirt",
                "price": 1299,
                "currency": "INR",
                "image_url": None,
                "product_url": "https://example.com/shirt",
                "seller": "Store",
                "category": "topwear",
                "query": "white shirt",
            }
        ]
    }

    save_response = client.put("/api/v1/outfits/me", json=payload, headers=headers)
    assert save_response.status_code == 200
    assert len(save_response.json()["items"]) == 1

    get_response = client.get("/api/v1/outfits/me", headers=headers)
    assert get_response.status_code == 200
    assert get_response.json()["items"][0]["title"] == "White Shirt"


def test_empty_outfit_for_new_user():
    token = _register_and_login()
    response = client.get("/api/v1/outfits/me", headers=_auth_headers(token))
    assert response.status_code == 200
    assert response.json()["items"] == []
