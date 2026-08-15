import urllib.parse
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.product_search.factory import get_product_search_provider
from app.services.product_search.providers.mock_catalog import (
    MockCatalogProductSearchProvider,
)
from app.services.product_search.providers.noop import NoOpProductSearchProvider
from app.services.product_search.providers.serpapi import (
    ProductSearchConfigurationError,
    ProductSearchInvalidResponseError,
    ProductSearchNetworkError,
    ProductSearchTimeoutError,
    SerpAPIProductSearchProvider,
    map_serpapi_shopping_result,
)

client = TestClient(app)


def _sample_serpapi_record(**overrides: Any) -> dict[str, Any]:
    record = {
        "position": 1,
        "title": "Men's Casual Shirt",
        "product_link": "https://example.com/products/shirt-1",
        "product_id": "12345",
        "source": "Example Store",
        "price": "₹1,299",
        "extracted_price": 1299,
        "rating": 4.3,
        "reviews": 120,
        "thumbnail": "https://example.com/images/shirt-1.jpg",
        "snippet": "A comfortable casual shirt.",
    }
    record.update(overrides)
    return record


def _sample_serpapi_payload(records: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "shopping_results": records
        if records is not None
        else [_sample_serpapi_record()],
    }


def test_noop_provider_returns_empty_results():
    provider = NoOpProductSearchProvider()

    results = provider.search_products("men casual shirts", limit=10)

    assert provider.provider_name == "noop"
    assert results == []


def test_factory_returns_mock_when_search_disabled(monkeypatch):
    monkeypatch.setattr(
        "app.services.product_search.factory.settings.PRODUCT_SEARCH_ENABLED",
        False,
    )
    monkeypatch.setattr(
        "app.services.product_search.factory.settings.PRODUCT_SEARCH_PROVIDER",
        "serpapi",
    )
    provider = get_product_search_provider()
    assert isinstance(provider, MockCatalogProductSearchProvider)


def test_factory_returns_noop_when_explicit_noop_provider(monkeypatch):
    monkeypatch.setattr(
        "app.services.product_search.factory.settings.PRODUCT_SEARCH_ENABLED",
        False,
    )
    monkeypatch.setattr(
        "app.services.product_search.factory.settings.PRODUCT_SEARCH_PROVIDER",
        "noop",
    )
    provider = get_product_search_provider()
    assert isinstance(provider, NoOpProductSearchProvider)


def test_map_serpapi_shopping_result_parses_available_fields():
    product = map_serpapi_shopping_result(_sample_serpapi_record())

    assert product.external_id == "12345"
    assert product.title == "Men's Casual Shirt"
    assert product.description == "A comfortable casual shirt."
    assert product.price == 1299.0
    assert product.currency == "INR"
    assert product.rating == 4.3
    assert product.review_count == 120
    assert str(product.image_url) == "https://example.com/images/shirt-1.jpg"
    assert str(product.product_url) == "https://example.com/products/shirt-1"
    assert product.seller == "Example Store"
    assert product.source == "Example Store"
    assert product.brand is None
    assert product.category is None


def test_map_serpapi_shopping_result_handles_missing_optional_fields():
    product = map_serpapi_shopping_result(
        _sample_serpapi_record(
            rating=None,
            reviews=None,
            snippet=None,
            thumbnail=None,
            source=None,
            price="1299",
            extracted_price=1299,
        )
    )

    assert product.rating is None
    assert product.review_count is None
    assert product.description is None
    assert product.image_url is None
    assert product.seller is None
    assert product.source == "serpapi"


def test_map_serpapi_shopping_result_uses_explicit_brand_when_present():
    product = map_serpapi_shopping_result(
        _sample_serpapi_record(brand="UrbanThread")
    )

    assert product.brand == "UrbanThread"


def test_serpapi_build_search_url_includes_india_localization():
    provider = SerpAPIProductSearchProvider(api_key="test-key")
    url = provider._build_search_url(query="men casual shirts", limit=10)
    params = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)

    assert params["engine"] == ["google_shopping"]
    assert params["q"] == ["men casual shirts"]
    assert params["gl"] == ["in"]
    assert params["hl"] == ["en"]
    assert params["num"] == ["10"]


def test_serpapi_provider_parses_mocked_response():
    provider = SerpAPIProductSearchProvider(
        api_key="test-key",
        fetch_json=lambda _url: _sample_serpapi_payload(),
    )

    results = provider.search_products("men casual shirts", limit=5)

    assert provider.provider_name == "serpapi"
    assert len(results) == 1
    assert results[0].external_id == "12345"


def test_serpapi_provider_raises_on_invalid_response_shape():
    provider = SerpAPIProductSearchProvider(
        api_key="test-key",
        fetch_json=lambda _url: {"shopping_results": "bad"},
    )

    with pytest.raises(ProductSearchInvalidResponseError, match="must be a list"):
        provider.search_products("shirts", limit=5)


def test_serpapi_provider_raises_on_provider_error_message():
    provider = SerpAPIProductSearchProvider(
        api_key="test-key",
        fetch_json=lambda _url: {"error": "Invalid API key."},
    )

    with pytest.raises(ProductSearchInvalidResponseError, match="Invalid API key"):
        provider.search_products("shirts", limit=5)


def test_serpapi_provider_raises_on_timeout(monkeypatch):
    def _raise_timeout(_request, timeout):
        raise TimeoutError("timed out")

    monkeypatch.setattr("urllib.request.urlopen", _raise_timeout)

    provider = SerpAPIProductSearchProvider(api_key="test-key")

    with pytest.raises(ProductSearchTimeoutError, match="Timed out"):
        provider.search_products("shirts", limit=5)


def test_serpapi_provider_raises_on_network_error(monkeypatch):
    import urllib.error

    def _raise_http_error(_request, timeout):
        raise urllib.error.HTTPError(
            url="https://serpapi.com/search.json",
            code=500,
            msg="Internal Server Error",
            hdrs=None,
            fp=None,
        )

    monkeypatch.setattr("urllib.request.urlopen", _raise_http_error)

    provider = SerpAPIProductSearchProvider(api_key="test-key")

    with pytest.raises(ProductSearchNetworkError, match="HTTP status 500"):
        provider.search_products("shirts", limit=5)


def test_serpapi_provider_requires_api_key():
    provider = SerpAPIProductSearchProvider(api_key="")

    with pytest.raises(ProductSearchConfigurationError, match="not configured"):
        provider.search_products("shirts", limit=5)


def test_mock_catalog_provider_returns_fashion_results_with_images():
    provider = MockCatalogProductSearchProvider()

    results = provider.search_products("white shirt party wear", limit=15)

    assert provider.provider_name == "mock"
    assert len(results) == 15
    assert all(item.image_url is not None for item in results)
    assert all(item.price is not None for item in results)


def test_product_search_api_returns_noop_empty_results_by_default(monkeypatch):
    monkeypatch.setattr(
        "app.api.product_search.get_product_search_provider",
        lambda: NoOpProductSearchProvider(),
    )
    response = client.get(
        "/api/v1/product-search",
        params={"query": "men casual shirts", "limit": 5},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload == {
        "query": "men casual shirts",
        "provider": "noop",
        "items": [],
        "count": 0,
    }


def test_product_search_api_rejects_empty_query():
    response = client.get(
        "/api/v1/product-search",
        params={"query": "   "},
    )

    assert response.status_code == 422


def test_product_search_api_rejects_limit_above_max(monkeypatch):
    monkeypatch.setattr(
        "app.api.product_search.settings.PRODUCT_SEARCH_MAX_LIMIT",
        20,
    )

    response = client.get(
        "/api/v1/product-search",
        params={"query": "shirts", "limit": 25},
    )

    assert response.status_code == 422
    assert "limit cannot exceed 20" in response.json()["detail"]


def test_product_search_api_returns_serpapi_results_with_mocked_provider(monkeypatch):
    monkeypatch.setattr("app.core.config.settings.PRODUCT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.core.config.settings.PRODUCT_SEARCH_PROVIDER", "serpapi")
    monkeypatch.setattr("app.core.config.settings.SERPAPI_API_KEY", "test-key")
    monkeypatch.setattr(
        "app.api.product_search.get_product_search_provider",
        lambda: SerpAPIProductSearchProvider(
            api_key="test-key",
            fetch_json=lambda _url: _sample_serpapi_payload(),
        ),
    )

    response = client.get(
        "/api/v1/product-search",
        params={"query": "men casual shirts", "limit": 5},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["query"] == "men casual shirts"
    assert payload["provider"] == "serpapi"
    assert payload["count"] == 1
    assert payload["items"][0]["external_id"] == "12345"
    assert payload["items"][0]["title"] == "Men's Casual Shirt"


def test_product_search_api_handles_provider_configuration_error(monkeypatch):
    monkeypatch.setattr(
        "app.api.product_search.get_product_search_provider",
        lambda: SerpAPIProductSearchProvider(api_key=""),
    )

    response = client.get(
        "/api/v1/product-search",
        params={"query": "shirts", "limit": 5},
    )

    assert response.status_code == 503
    assert "not configured" in response.json()["detail"]


def test_product_search_api_handles_provider_timeout(monkeypatch):
    class _TimeoutProvider:
        provider_name = "serpapi"

        def search_products(self, query: str, limit: int = 20):
            raise ProductSearchTimeoutError("Timed out while fetching product search results.")

    monkeypatch.setattr(
        "app.api.product_search.get_product_search_provider",
        lambda: _TimeoutProvider(),
    )

    response = client.get(
        "/api/v1/product-search",
        params={"query": "shirts", "limit": 5},
    )

    assert response.status_code == 504


def test_products_api_regression_route_still_registered():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/api/v1/products" in response.json()["paths"]


def test_recommendations_api_regression_still_requires_authentication():
    response = client.get("/api/v1/recommendations")

    assert response.status_code == 401


def test_affiliate_click_route_still_registered():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/api/v1/affiliate/click/{product_id}" in response.json()["paths"]
