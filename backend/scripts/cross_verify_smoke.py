"""Quick cross-verification smoke test for Priorities 1-4."""
import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))


email = f"crossverify-{uuid.uuid4().hex[:8]}@example.com"
password = "password123"

# Health
r = client.get("/health")
check("Health endpoint", r.status_code == 200)

# Auth
r = client.post(
    "/api/v1/auth/register",
    json={"email": email, "password": password, "full_name": "Cross Verify"},
)
check("Register", r.status_code == 201, f"is_verified={r.json().get('is_verified')}")

r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
token = r.json().get("access_token")
headers = {"Authorization": f"Bearer {token}"}
check("Login", r.status_code == 200 and bool(token))

# Catalog
client.post("/api/v1/ingestion/mock")
products = client.get("/api/v1/products?page_size=1").json()["items"]
product_id = products[0]["id"]
check("Catalog + ingestion", bool(products))

# Profile + size
client.post(
    "/api/v1/profile",
    json={
        "gender": "male",
        "height_cm": 175,
        "weight_kg": 72,
        "preferred_size": "L",
        "email_recommendations": True,
        "email_marketing": False,
        "email_price_alerts": True,
    },
    headers=headers,
)
r = client.get(f"/api/v1/size-recommendation/{product_id}", headers=headers)
check(
    "Size recommendation (preferred_size)",
    r.status_code == 200 and r.json()["recommended_size"] == "L",
)

# Wishlist
r = client.post(f"/api/v1/wishlist/{product_id}", headers=headers)
check("Wishlist add", r.status_code == 201)

# Search history
r = client.post(
    "/api/v1/search-history",
    json={"query": "shirts", "source": "catalog"},
    headers=headers,
)
check("Search history", r.status_code == 201)

# Recently viewed
client.post(
    "/api/v1/interactions",
    json={"product_id": product_id, "interaction_type": "view"},
    headers=headers,
)
r = client.get("/api/v1/interactions/recently-viewed", headers=headers)
check("Recently viewed", r.status_code == 200 and len(r.json()) >= 1)

# Outfit persistence
r = client.put(
    "/api/v1/outfits/me",
    json={
        "items": [
            {
                "external_id": "x1",
                "title": "Shirt",
                "price": 999,
                "currency": "INR",
                "image_url": None,
                "product_url": "http://example.com/shirt",
                "seller": "Store",
                "category": "topwear",
            }
        ]
    },
    headers=headers,
)
check("Outfit save", r.status_code == 200)
r = client.get("/api/v1/outfits/me", headers=headers)
check("Outfit load", r.status_code == 200 and len(r.json()["items"]) == 1)

# Recommendations
r = client.get("/api/v1/recommendations?limit=10", headers=headers)
items = r.json().get("items", [])
check("Recommendations API", r.status_code == 200)
has_alternatives = any(item.get("alternatives") for item in items)
check(
    "Alternatives in recommendations",
    has_alternatives or len(items) == 0,
    "empty catalog or no category matches is OK",
)

# Password reset
r = client.post("/api/v1/auth/forgot-password", json={"email": email})
check("Forgot password", r.status_code == 200)

# Notification fields
r = client.get("/api/v1/profile", headers=headers)
profile = r.json()
check(
    "Notification preferences on profile",
    profile.get("email_recommendations") is True
    and profile.get("email_marketing") is False,
)

# Email verification endpoint exists
r = client.post("/api/v1/auth/resend-verification", headers=headers)
check("Resend verification", r.status_code == 400)  # already verified in dev

print("=== CROSS-VERIFICATION SMOKE TEST ===")
for name, ok, detail in results:
    status = "PASS" if ok else "FAIL"
    suffix = f" ({detail})" if detail else ""
    print(f"[{status}] {name}{suffix}")

failed = sum(1 for _, ok, _ in results if not ok)
print(f"--- {len(results) - failed}/{len(results)} passed ---")
raise SystemExit(1 if failed else 0)
