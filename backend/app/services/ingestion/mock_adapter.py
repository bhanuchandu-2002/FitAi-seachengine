from app.schemas.ingestion import NormalizedProduct
from app.services.ingestion.base import ProductSourceAdapter


class MockProductAdapter(ProductSourceAdapter):
    """Development-only adapter that returns deterministic mock products."""

    @property
    def source_name(self) -> str:
        return "mock"

    def fetch_products(self) -> list[NormalizedProduct]:
        return [
            NormalizedProduct(
                title="Mock Casual Shirt",
                description="A development mock casual shirt.",
                brand="MockBrand",
                category="tops",
                subcategory="shirts",
                gender="male",
                price=1299.0,
                currency="inr",
                rating=4.1,
                review_count=12,
                image_url="https://placehold.co/400x500/f5f5f4/44403c?text=Mock+Shirt",
                product_url="https://example.com/mock/products/shirt",
                affiliate_url="https://example.com/mock/affiliate/shirt",
                source=self.source_name,
                source_product_id="mock-001",
                is_active=True,
            ),
            NormalizedProduct(
                title="Mock Slim Jeans",
                description="A development mock pair of jeans.",
                brand="MockDenim",
                category="bottoms",
                subcategory="jeans",
                gender="female",
                price=2199.0,
                currency="inr",
                rating=4.4,
                review_count=25,
                image_url="https://placehold.co/400x500/f5f5f4/44403c?text=Mock+Jeans",
                product_url="https://example.com/mock/products/jeans",
                source=self.source_name,
                source_product_id="mock-002",
                is_active=True,
            ),
            NormalizedProduct(
                title="Mock Running Shoes",
                description="A development mock pair of running shoes.",
                brand="MockFit",
                category="footwear",
                subcategory="sneakers",
                gender="unisex",
                price=3499.0,
                currency="inr",
                rating=4.6,
                review_count=40,
                image_url="https://placehold.co/400x500/f5f5f4/44403c?text=Mock+Shoes",
                product_url="https://example.com/mock/products/shoes",
                source=self.source_name,
                source_product_id="mock-003",
                is_active=True,
            ),
        ]
