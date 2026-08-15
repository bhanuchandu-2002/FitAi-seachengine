import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _register_user() -> tuple[str, str]:
    email = f"reset-user-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Reset User"},
    )
    return email, password


def test_forgot_password_returns_token_in_debug_mode():
    email, _ = _register_user()

    response = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": email},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["message"]
    assert payload["reset_token"]


def test_reset_password_with_valid_token():
    email, old_password = _register_user()

    forgot = client.post("/api/v1/auth/forgot-password", json={"email": email})
    reset_token = forgot.json()["reset_token"]

    reset_response = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "newpassword99"},
    )
    assert reset_response.status_code == 200
    assert reset_response.json()["access_token"]

    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": old_password},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "newpassword99"},
    )
    assert new_login.status_code == 200


def test_forgot_password_unknown_email_still_returns_success():
    response = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": f"missing-{uuid.uuid4().hex[:8]}@example.com"},
    )
    assert response.status_code == 200
    assert response.json()["reset_token"] is None
