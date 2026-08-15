"""Generates rich fashion catalog results when external search (SerpAPI) is unavailable."""

from __future__ import annotations

import hashlib
import re
from urllib.parse import quote

from app.services.product_search.base import ProductSearchProvider
from app.services.product_search.schemas import ProductSearchResult

# Curated Unsplash fashion images (w=600 h=750 crop)
FASHION_IMAGES = [
    "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1542272604-787c3835535d?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1483985988354-763728e1935b?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1490481651871-ab68de25d43d?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1469334031218-e382a71b716b?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1434389677669-e08b4cac3105?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1509631179647-0177331693ae?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1552374196-1ab2a1c593e8?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1617137968427-85924c800a22?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1620799140408-edc6dcb6d633?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1583743814966-8936f5b7be1a?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1618354691373-d851c5c3a990?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1624378515194-6bbdb73f2194?w=600&h=750&fit=crop&q=80",
]

BRANDS = [
    "UrbanThread",
    "SilkRoute",
    "ClassicWeave",
    "StreetLane",
    "MonoFit",
    "LuxeLane",
    "TerraCraft",
    "CraftHaus",
    "NovaStyle",
    "Indigo Co",
]

SELLERS = ["Myntra", "Flipkart", "Amazon Fashion", "Ajio", "Nykaa Fashion"]

STYLE_SUFFIXES = [
    "Essential",
    "Premium",
    "Classic",
    "Studio",
    "Signature",
    "Edition",
    "Collection",
    "Line",
]


def _query_seed(query: str) -> int:
    digest = hashlib.md5(query.lower().strip().encode()).hexdigest()
    return int(digest[:8], 16)


def _title_case(words: str) -> str:
    return " ".join(word.capitalize() for word in words.split())


class MockCatalogProductSearchProvider(ProductSearchProvider):
    """Returns realistic demo web results with fashion imagery for development."""

    @property
    def provider_name(self) -> str:
        return "mock"

    def search_products(
        self,
        query: str,
        limit: int = 20,
    ) -> list[ProductSearchResult]:
        normalized = re.sub(r"\s+", " ", query.strip())
        if not normalized:
            return []

        capped = min(max(limit, 1), 20)
        seed = _query_seed(normalized)
        base_words = _title_case(normalized)

        items: list[ProductSearchResult] = []
        for index in range(capped):
            item_seed = seed + index * 9973
            brand = BRANDS[item_seed % len(BRANDS)]
            suffix = STYLE_SUFFIXES[(item_seed // 7) % len(STYLE_SUFFIXES)]
            seller = SELLERS[(item_seed // 3) % len(SELLERS)]
            image = FASHION_IMAGES[(item_seed // 5) % len(FASHION_IMAGES)]

            title = f"{brand} {base_words} {suffix}"

            price_base = 799 + (item_seed % 4200)
            rating = round(3.8 + (item_seed % 12) / 10, 1)
            reviews = 40 + (item_seed % 900)
            external_id = f"mock-{hashlib.sha1(f'{normalized}:{index}'.encode()).hexdigest()[:12]}"

            slug = quote(normalized.lower().replace(" ", "-"))
            items.append(
                ProductSearchResult(
                    external_id=external_id,
                    title=title[:255],
                    description=f"{base_words} from {brand}. Available on {seller}.",
                    brand=brand,
                    category="fashion",
                    price=float(price_base),
                    currency="INR",
                    rating=rating,
                    review_count=reviews,
                    image_url=image,
                    product_url=f"https://www.google.com/search?tbm=shop&q={slug}+{index}",
                    seller=seller,
                    source="mock-web",
                )
            )

        return items
