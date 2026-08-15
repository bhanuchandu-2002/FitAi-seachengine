import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database.session import SessionLocal
from app.main import app
from app.models.cart_item import CartItem
from app.models.order import Order
from app.models.product_review import ProductReview

client = TestClient(app)


def _register_and_login() -> tuple[str, str]:
    email = f"marketplace-{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Marketplace User"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    return email, login.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _seed_product() -> str:
    response = client.post("/api/v1/ingestion/mock")
    assert response.status_code == 200
    products = client.get("/api/v1/products?page_size=1")
    assert products.status_code == 200
    return products.json()["items"][0]["id"]


@pytest.fixture(autouse=True)
def cleanup_marketplace_data():
    yield
    db = SessionLocal()
    try:
        db.execute(delete(ProductReview))
        db.execute(delete(CartItem))
        db.execute(delete(Order))
        db.commit()
    finally:
        db.close()


def test_delivery_check_serviceable_pincode():
    response = client.get("/api/v1/delivery/check", params={"pincode": "530001", "order_total": 999})
    assert response.status_code == 200
    payload = response.json()
    assert payload["serviceable"] is True
    assert payload["district"] == "Visakhapatnam"
    assert payload["state"] == "Andhra Pradesh"
    assert payload["locality"]
    assert len(payload["areas"]) >= 1


def test_delivery_check_area_level_pincode():
    response = client.get("/api/v1/delivery/check", params={"pincode": "531033", "order_total": 999})
    assert response.status_code == 200
    payload = response.json()
    assert payload["serviceable"] is True
    assert payload["district"] == "Visakhapatnam"
    assert payload["state"] == "Andhra Pradesh"
    area_names = {area["name"] for area in payload["areas"]}
    assert "Munagapaka" in area_names
    assert payload["block"] == "Anakapalle"


def test_delivery_check_hyderabad_pincode():
    response = client.get("/api/v1/delivery/check", params={"pincode": "500001", "order_total": 999})
    assert response.status_code == 200
    payload = response.json()
    assert payload["serviceable"] is True
    assert payload["city"] == "Hyderabad"
    assert payload["state"] == "Telangana"
    assert payload["cod_available"] is True


def test_delivery_check_delhi_pincode():
    response = client.get("/api/v1/delivery/check", params={"pincode": "110001", "order_total": 999})
    assert response.status_code == 200
    payload = response.json()
    assert payload["serviceable"] is True
    assert payload["state"] == "Delhi"


def test_delivery_check_kerala_pincode():
    response = client.get("/api/v1/delivery/check", params={"pincode": "682001", "order_total": 999})
    assert response.status_code == 200
    payload = response.json()
    assert payload["serviceable"] is True
    assert payload["state"] == "Kerala"


def test_delivery_check_northeast_pincode():
    response = client.get("/api/v1/delivery/check", params={"pincode": "795001", "order_total": 999})
    assert response.status_code == 200
    payload = response.json()
    assert payload["serviceable"] is True
    assert payload["state"] == "Manipur"


def test_delivery_check_unknown_pincode():
    response = client.get("/api/v1/delivery/check", params={"pincode": "999999", "order_total": 0})
    assert response.status_code == 200
    payload = response.json()
    assert payload["serviceable"] is False


def test_delivery_check_invalid_pincode():
    response = client.get("/api/v1/delivery/check", params={"pincode": "123", "order_total": 0})
    assert response.status_code == 422


def test_cart_requires_auth():
    response = client.get("/api/v1/cart")
    assert response.status_code == 401


def test_cart_add_list_checkout_and_review_flow():
    _, token = _register_and_login()
    product_id = _seed_product()
    headers = _auth_headers(token)

    add = client.post(
        "/api/v1/cart",
        json={"product_id": product_id, "quantity": 1, "size": "M"},
        headers=headers,
    )
    assert add.status_code == 201
    item_id = add.json()["id"]

    cart = client.get("/api/v1/cart", headers=headers)
    assert cart.status_code == 200
    assert cart.json()["item_count"] == 1
    assert cart.json()["subtotal"] > 0

    checkout = client.post(
        "/api/v1/checkout",
        json={
            "payment_method": "cod",
            "shipping_name": "Test User",
            "shipping_phone": "9876543210",
            "shipping_address": "12 MG Road",
            "shipping_city": "Bengaluru",
            "shipping_state": "Karnataka",
            "shipping_pincode": "560001",
        },
        headers=headers,
    )
    assert checkout.status_code == 201
    order = checkout.json()
    assert order["payment_method"] == "cod"
    assert len(order["items"]) == 1

    orders = client.get("/api/v1/orders", headers=headers)
    assert orders.status_code == 200
    assert orders.json()["total"] == 1

    review = client.post(
        f"/api/v1/products/{product_id}/reviews",
        json={
            "rating": 5,
            "title": "Great fit",
            "body": "Loved the quality and sizing.",
            "size_purchased": "M",
            "fit_feedback": "true_to_size",
        },
        headers=headers,
    )
    assert review.status_code == 201
    assert review.json()["rating"] == 5

    listed = client.get(f"/api/v1/products/{product_id}/reviews")
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1

    delete_item = client.delete(f"/api/v1/cart/{item_id}", headers=headers)
    assert delete_item.status_code in {204, 404}
