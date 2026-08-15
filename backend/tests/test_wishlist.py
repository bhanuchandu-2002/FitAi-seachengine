import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update

from app.database.session import SessionLocal
from app.main import app
from app.models.user import User
from app.models.wishlist import WishlistItem

client = TestClient(app)


def _register_and_login(*, admin: bool = False) -> tuple[str, str]:
    email = f"wishlist-user-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Wishlist User"},
    )

    if admin:
        db = SessionLocal()
        try:
            db.execute(
                update(User).where(User.email == email).values(is_admin=True)
            )
            db.commit()
        finally:
            db.close()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    token = login.json()["access_token"]
    return email, token


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _seed_product() -> str:
    response = client.post("/api/v1/ingestion/mock")
    assert response.status_code == 200
    products = client.get("/api/v1/products?page_size=1")
    assert products.status_code == 200
    return products.json()["items"][0]["id"]


@pytest.fixture(autouse=True)
def cleanup_wishlist():
    yield
    db = SessionLocal()
    try:
        db.execute(delete(WishlistItem))
        db.commit()
    finally:
        db.close()


def test_add_and_list_wishlist_items():
    _, token = _register_and_login()
    product_id = _seed_product()

    add_response = client.post(
        f"/api/v1/wishlist/{product_id}",
        headers=_auth_headers(token),
    )
    assert add_response.status_code == 201
    assert add_response.json()["product_id"] == product_id

    list_response = client.get("/api/v1/wishlist", headers=_auth_headers(token))
    assert list_response.status_code == 200
    payload = list_response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["product"]["id"] == product_id


def test_wishlist_status_and_remove():
    _, token = _register_and_login()
    product_id = _seed_product()
    headers = _auth_headers(token)

    client.post(f"/api/v1/wishlist/{product_id}", headers=headers)

    status_response = client.get(
        f"/api/v1/wishlist/{product_id}/status",
        headers=headers,
    )
    assert status_response.status_code == 200
    assert status_response.json()["in_wishlist"] is True

    delete_response = client.delete(f"/api/v1/wishlist/{product_id}", headers=headers)
    assert delete_response.status_code == 204

    status_response = client.get(
        f"/api/v1/wishlist/{product_id}/status",
        headers=headers,
    )
    assert status_response.json()["in_wishlist"] is False


def test_wishlist_requires_auth():
    product_id = _seed_product()
    response = client.get("/api/v1/wishlist")
    assert response.status_code == 401

    response = client.post(f"/api/v1/wishlist/{product_id}")
    assert response.status_code == 401


def test_duplicate_wishlist_item_returns_conflict():
    _, token = _register_and_login()
    product_id = _seed_product()
    headers = _auth_headers(token)

    client.post(f"/api/v1/wishlist/{product_id}", headers=headers)
    duplicate = client.post(f"/api/v1/wishlist/{product_id}", headers=headers)
    assert duplicate.status_code == 409
