import uuid
from unittest.mock import patch
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import update

from app.core.security import create_email_verification_token
from app.database.session import SessionLocal
from app.main import app
from app.models.user import User

client = TestClient(app)


def test_register_auto_verifies_without_smtp():
    email = f"auto-verify-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "password123",
            "full_name": "Auto Verify",
        },
    )
    assert response.status_code == 201
    assert response.json()["is_verified"] is True


@patch("app.services.email_service.is_email_configured", return_value=True)
@patch("app.services.email_service.send_verification_email")
def test_register_sends_verification_when_smtp_configured(mock_send, _mock_configured):
    email = f"smtp-user-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "password123",
            "full_name": "SMTP User",
        },
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["is_verified"] is False
    assert payload["verification_token"] is None
    mock_send.assert_called_once()


def test_verify_email_with_valid_token():
    email = f"verify-{uuid.uuid4().hex[:8]}@example.com"
    register = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "password123",
            "full_name": "Verify User",
        },
    )
    user_id = UUID(register.json()["id"])

    db = SessionLocal()
    try:
        db.execute(update(User).where(User.id == user_id).values(is_verified=False))
        db.commit()
    finally:
        db.close()

    token = create_email_verification_token(user_id)
    verify = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert verify.status_code == 200
    assert verify.json()["access_token"]

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "password123"},
    )
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert me.json()["is_verified"] is True


@patch("app.services.email_service.is_email_configured", return_value=True)
@patch("app.services.email_service.send_password_reset_email")
@patch("app.services.email_service.send_verification_email")
def test_forgot_password_sends_email_when_smtp_configured(
    _mock_verify, mock_send, _mock_configured
):
    email = f"reset-smtp-{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "password123", "full_name": "Reset SMTP"},
    )
    response = client.post("/api/v1/auth/forgot-password", json={"email": email})
    assert response.status_code == 200
    assert response.json()["reset_token"] is None
    mock_send.assert_called_once()
