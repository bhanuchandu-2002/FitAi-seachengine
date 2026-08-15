import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, update

from app.database.session import SessionLocal
from app.main import app
from app.models.user import User

client = TestClient(app)


def _register_and_login() -> tuple[str, str]:
    email = f"admin-mgmt-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Admin Mgmt"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    return email, login.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _promote_admin(email: str) -> None:
    db = SessionLocal()
    try:
        db.execute(update(User).where(User.email == email).values(is_admin=True))
        db.commit()
    finally:
        db.close()


@pytest.fixture(autouse=True)
def cleanup_users():
    yield
    db = SessionLocal()
    try:
        db.execute(delete(User).where(User.email.like("admin-mgmt-%@example.com")))
        db.commit()
    finally:
        db.close()


def test_admin_can_list_users():
    email, token = _register_and_login()
    _promote_admin(email)
    headers = _auth_headers(token)

    response = client.get("/api/v1/admin/users", headers=headers)
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] >= 1
    assert any(item["email"] == email for item in payload["items"])


def test_non_admin_cannot_list_users():
    _, token = _register_and_login()
    response = client.get("/api/v1/admin/users", headers=_auth_headers(token))
    assert response.status_code == 403


def test_admin_can_promote_user():
    admin_email, admin_token = _register_and_login()
    _promote_admin(admin_email)

    target_email = f"admin-mgmt-target-{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/v1/auth/register",
        json={
            "email": target_email,
            "password": "password123",
            "full_name": "Target User",
        },
    )
    target = client.get(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
    ).json()
    target_user = next(item for item in target["items"] if item["email"] == target_email)

    update_response = client.patch(
        f"/api/v1/admin/users/{target_user['id']}",
        json={"is_admin": True},
        headers=_auth_headers(admin_token),
    )
    assert update_response.status_code == 200
    assert update_response.json()["is_admin"] is True
