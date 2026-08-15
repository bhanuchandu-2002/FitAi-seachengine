import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database.session import SessionLocal
from app.main import app
from app.models.product_interaction import ProductInteraction

client = TestClient(app)


def _register_and_login() -> str:
    email = f"recent-user-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Recent User"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    return login.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def cleanup_interactions():
    yield
    db = SessionLocal()
    try:
        db.execute(delete(ProductInteraction))
        db.commit()
    finally:
        db.close()


def test_recently_viewed_returns_unique_products():
    token = _register_and_login()
    headers = _auth_headers(token)

    client.post("/api/v1/ingestion/mock")
    products = client.get("/api/v1/products?page_size=2").json()["items"]
    assert len(products) >= 2

    for product in products:
        client.post(
            "/api/v1/interactions",
            json={"product_id": product["id"], "interaction_type": "view"},
            headers=headers,
        )

    response = client.get("/api/v1/interactions/recently-viewed", headers=headers)
    assert response.status_code == 200
    viewed = response.json()
    assert len(viewed) == 2
    assert viewed[0]["id"] in {products[0]["id"], products[1]["id"]}
