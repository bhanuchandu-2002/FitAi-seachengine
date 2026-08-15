from abc import ABC, abstractmethod

from app.schemas.ingestion import NormalizedProduct


class ProductSourceAdapter(ABC):
    """Abstract interface for external product source adapters."""

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Return the source identifier for ingested products."""

    @abstractmethod
    def fetch_products(self) -> list[NormalizedProduct]:
        """Fetch and return normalized products from the source."""
