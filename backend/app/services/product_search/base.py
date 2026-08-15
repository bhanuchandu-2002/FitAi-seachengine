from abc import ABC, abstractmethod

from app.services.product_search.schemas import ProductSearchResult


class ProductSearchProvider(ABC):
    """Abstract interface for external product search providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider identifier used in API responses."""

    @abstractmethod
    def search_products(
        self,
        query: str,
        limit: int = 20,
    ) -> list[ProductSearchResult]:
        """Search for external products and return normalized provider-level results."""
