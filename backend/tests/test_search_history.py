import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database.session import SessionLocal
from app.main import app
from app.models.search_history import SearchHistory

client = TestClient(app)


def _register_and_login() -> tuple[str, str]:
    email = f"search-user-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Search User"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    return email, login.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def cleanup_search_history():
    yield
    db = SessionLocal()
    try:
        db.execute(delete(SearchHistory))
        db.commit()
    finally:
        db.close()


def test_record_and_list_search_history():
    _, token = _register_and_login()
    headers = _auth_headers(token)

    create_response = client.post(
        "/api/v1/search-history",
        json={"query": "white sneakers", "source": "catalog"},
        headers=headers,
    )
    assert create_response.status_code == 201

    list_response = client.get("/api/v1/search-history", headers=headers)
    assert list_response.status_code == 200
    items = list_response.json()["items"]
    assert len(items) == 1
    assert items[0]["query"] == "white sneakers"


def test_search_history_dedupes_same_query():
    _, token = _register_and_login()
    headers = _auth_headers(token)

    client.post(
        "/api/v1/search-history",
        json={"query": "summer dress", "source": "catalog"},
        headers=headers,
    )
    client.post(
        "/api/v1/search-history",
        json={"query": "summer dress", "source": "catalog"},
        headers=headers,
    )

    list_response = client.get("/api/v1/search-history", headers=headers)
    assert len(list_response.json()["items"]) == 1


def test_clear_search_history():
    _, token = _register_and_login()
    headers = _auth_headers(token)

    client.post(
        "/api/v1/search-history",
        json={"query": "formal shirt", "source": "web"},
        headers=headers,
    )
    delete_response = client.delete("/api/v1/search-history", headers=headers)
    assert delete_response.status_code == 204

    list_response = client.get("/api/v1/search-history", headers=headers)
    assert list_response.json()["items"] == []
