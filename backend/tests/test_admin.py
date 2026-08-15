import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, update

from app.database.session import SessionLocal
from app.main import app
from app.models.user import User

client = TestClient(app)


def _register_and_login(*, admin: bool = False) -> tuple[str, str]:
    email = f"admin-user-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Admin User"},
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
    return email, login.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def cleanup_admin_users():
    yield
    db = SessionLocal()
    try:
        db.execute(delete(User).where(User.email.like("admin-user-%@example.com")))
        db.commit()
    finally:
        db.close()


def test_admin_stats_requires_admin():
    _, token = _register_and_login(admin=False)
    response = client.get("/api/v1/admin/stats", headers=_auth_headers(token))
    assert response.status_code == 403


def test_admin_stats_available_for_admin():
    _, token = _register_and_login(admin=True)
    response = client.get("/api/v1/admin/stats", headers=_auth_headers(token))
    assert response.status_code == 200
    payload = response.json()
    assert "total_users" in payload
    assert "total_products" in payload
    assert "total_wishlist_items" in payload


def test_admin_ingestion_mock():
    _, token = _register_and_login(admin=True)
    response = client.post(
        "/api/v1/admin/ingestion/mock",
        headers=_auth_headers(token),
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "mock"
    assert payload["total"] >= 0
