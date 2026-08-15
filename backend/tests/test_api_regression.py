from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_returns_200():
    response = client.get("/")
    assert response.status_code == 200


def test_health_returns_200():
    response = client.get("/health")
    assert response.status_code == 200


def test_recommendations_requires_authentication():
    response = client.get("/api/v1/recommendations")
    assert response.status_code == 401


def test_local_ingestion_endpoint_available():
    response = client.post("/api/v1/ingestion/local")
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "local_catalog"
    assert payload["received"] == 30


def test_mock_ingestion_endpoint_available():
    response = client.post("/api/v1/ingestion/mock")
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "mock"
    assert payload["received"] == 3
