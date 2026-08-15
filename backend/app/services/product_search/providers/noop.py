from app.services.product_search.base import ProductSearchProvider
from app.services.product_search.schemas import ProductSearchResult


class NoOpProductSearchProvider(ProductSearchProvider):
    """Provider that returns no external search results when search is disabled."""

    @property
    def provider_name(self) -> str:
        return "noop"

    def search_products(
        self,
        query: str,
        limit: int = 20,
    ) -> list[ProductSearchResult]:
        return []
