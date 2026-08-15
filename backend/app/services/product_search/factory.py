from app.core.config import settings
from app.services.product_search.base import ProductSearchProvider
from app.services.product_search.providers.mock_catalog import (
    MockCatalogProductSearchProvider,
)
from app.services.product_search.providers.noop import NoOpProductSearchProvider
from app.services.product_search.providers.serpapi import SerpAPIProductSearchProvider


def get_product_search_provider() -> ProductSearchProvider:
    """Return the configured product search provider."""
    provider_name = settings.PRODUCT_SEARCH_PROVIDER.strip().lower()

    if provider_name == "noop":
        return NoOpProductSearchProvider()

    if not settings.PRODUCT_SEARCH_ENABLED:
        return MockCatalogProductSearchProvider()

    if provider_name == "serpapi":
        return SerpAPIProductSearchProvider()

    if provider_name == "mock":
        return MockCatalogProductSearchProvider()

    return MockCatalogProductSearchProvider()
