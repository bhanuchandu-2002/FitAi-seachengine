import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.schemas.outfit import (
    OutfitItemInput,
    OutfitRecommendationRequest,
    OutfitRecommendationResponse,
)
from app.services.outfit.outfit_service import generate_outfit_recommendation
from app.services.outfit.rules import (
    analyze_outfit_state,
    build_missing_suggestions,
    classify_category,
    normalize_item,
    normalize_occasion,
)
from app.services.product_search.base import ProductSearchProvider
from app.services.product_search.providers.noop import NoOpProductSearchProvider
from app.services.product_search.schemas import ProductSearchResult

client = TestClient(app)


@pytest.fixture(autouse=True)
def patch_outfit_api_product_search(monkeypatch):
    monkeypatch.setattr(
        "app.api.outfit_recommendation.get_product_search_provider",
        lambda: NoOpProductSearchProvider(),
    )


def _noop_provider() -> ProductSearchProvider:
    return NoOpProductSearchProvider()


def _search_result(
    *,
    external_id: str,
    title: str,
    query_suffix: str = "",
    price: float = 999.0,
    seller: str = "Example Store",
) -> ProductSearchResult:
    return ProductSearchResult(
        external_id=external_id,
        title=title,
        price=price,
        currency="INR",
        image_url=f"https://example.com/images/{external_id}.jpg",
        product_url=f"https://example.com/products/{external_id}{query_suffix}",
        seller=seller,
        source=seller,
    )


class _FakeProductSearchProvider(ProductSearchProvider):
    def __init__(
        self,
        results_by_query: dict[str, list[ProductSearchResult]] | None = None,
        failing_queries: set[str] | None = None,
    ) -> None:
        self._results_by_query = results_by_query or {}
        self._failing_queries = failing_queries or set()
        self.search_calls: list[tuple[str, int]] = []

    @property
    def provider_name(self) -> str:
        return "fake"

    def search_products(self, query: str, limit: int = 20) -> list[ProductSearchResult]:
        self.search_calls.append((query, limit))
        if query in self._failing_queries:
            raise RuntimeError(f"search failed for {query}")
        return self._results_by_query.get(query, [])[:limit]


def _shirt_request_payload(**overrides) -> dict:
    payload = {
        "items": [
            {
                "category": "shirt",
                "color": "blue",
                "style": "casual",
            }
        ],
        "occasion": "casual outing",
    }
    payload.update(overrides)
    return payload


# ---------------------------------------------------------------------------
# Rule helpers
# ---------------------------------------------------------------------------


def test_normalize_occasion_handles_missing_and_aliases():
    assert normalize_occasion(None) == "casual"
    assert normalize_occasion("  ") == "casual"
    assert normalize_occasion("Casual Outing") == "casual"


@pytest.mark.parametrize(
    ("category", "expected_group"),
    [
        ("shirt", "top"),
        ("t-shirt", "top"),
        ("top", "top"),
        ("jeans", "bottom"),
        ("pants", "bottom"),
        ("trousers", "bottom"),
        ("dress", "dress"),
        ("unknown-piece", "unknown"),
        (None, "unknown"),
    ],
)
def test_classify_category_supports_required_categories(category, expected_group):
    assert classify_category(category).value == expected_group


def test_normalize_item_handles_null_fields():
    item = normalize_item(category=None, color=None, style=None)
    assert item.category == "item"
    assert item.color is None
    assert item.style is None
    assert item.group.value == "unknown"


# ---------------------------------------------------------------------------
# 1. Shirt recommendation
# ---------------------------------------------------------------------------


def test_shirt_recommendation_returns_bottomwear_and_footwear():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="shirt", color="blue", style="casual")],
        occasion="casual outing",
        product_search_provider=_noop_provider(),
    )

    assert response.recommendation == (
        "For a casual outing, pair your blue shirt with beige chinos, and white sneakers."
    )
    categories = [item.category for item in response.recommended_items]
    assert categories == ["bottomwear", "footwear"]
    assert response.recommended_items[0].query == "beige chinos"
    assert response.recommended_items[1].query == "white sneakers"
    assert response.recommended_items[0].products == []
    assert response.recommended_items[1].products == []


@pytest.mark.parametrize("category", ["shirt", "t-shirt", "top"])
def test_top_category_variants_recommend_bottomwear_and_footwear(category):
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category=category, color="blue", style="casual")],
        occasion="casual",
        product_search_provider=_noop_provider(),
    )

    categories = {item.category for item in response.recommended_items}
    assert categories == {"bottomwear", "footwear"}


# ---------------------------------------------------------------------------
# 2. Jeans recommendation
# ---------------------------------------------------------------------------


def test_jeans_recommendation_returns_topwear_and_footwear():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="jeans", color="blue")],
        occasion="casual",
        product_search_provider=_noop_provider(),
    )

    assert "blue jeans" in response.recommendation
    categories = [item.category for item in response.recommended_items]
    assert categories == ["topwear", "footwear"]
    assert response.recommended_items[0].query == "white t-shirt"
    assert response.recommended_items[1].query == "white sneakers"


@pytest.mark.parametrize("category", ["pants", "trousers"])
def test_pants_category_variants_recommend_topwear_and_footwear(category):
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category=category, color="black")],
        occasion="casual",
        product_search_provider=_noop_provider(),
    )

    categories = {item.category for item in response.recommended_items}
    assert categories == {"topwear", "footwear"}
    assert response.recommended_items[0].query == "casual shirt"


# ---------------------------------------------------------------------------
# 3. Dress recommendation
# ---------------------------------------------------------------------------


def test_dress_recommendation_returns_complementary_items():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="dress", color="red")],
        occasion=None,
        product_search_provider=_noop_provider(),
    )

    assert "red dress" in response.recommendation
    assert response.recommended_items[0].category == "footwear"
    assert response.recommended_items[0].query == "comfortable sandals"
    assert response.recommended_items[1].category == "outerwear"
    assert response.recommended_items[1].query == "lightweight cardigan"


def test_formal_dress_recommendation_prefers_formal_accessories():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="dress", color="black", style="formal")],
        occasion="formal",
        product_search_provider=_noop_provider(),
    )

    categories = {item.category for item in response.recommended_items}
    assert categories == {"footwear", "accessories"}


# ---------------------------------------------------------------------------
# 4. Unknown category fallback
# ---------------------------------------------------------------------------


def test_unknown_category_fallback_returns_generic_outfit_pieces():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="jacket", color=None, style=None)],
        occasion="work",
        product_search_provider=_noop_provider(),
    )

    assert "jacket" in response.recommendation
    categories = {item.category for item in response.recommended_items}
    assert categories == {"topwear", "bottomwear", "footwear"}
    assert [item.query for item in response.recommended_items] == [
        "crisp white shirt",
        "tailored trousers",
        "leather formal shoes",
    ]


# ---------------------------------------------------------------------------
# 5. Missing optional fields
# ---------------------------------------------------------------------------


def test_missing_color_style_and_occasion_are_handled_safely():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="shirt")],
        occasion=None,
        product_search_provider=_noop_provider(),
    )

    assert "shirt" in response.recommendation
    assert len(response.recommended_items) == 2
    assert {item.category for item in response.recommended_items} == {
        "bottomwear",
        "footwear",
    }


def test_missing_item_fields_default_to_unknown_category_behavior():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category=None, color=None, style=None)],
        occasion=None,
        product_search_provider=_noop_provider(),
    )

    assert "item" in response.recommendation
    assert len(response.recommended_items) == 3


def test_outfit_recommendation_api_accepts_missing_optional_fields():
    response = client.post(
        "/api/v1/outfit-recommendation",
        json={"items": [{}]},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["recommendation"]
    assert len(payload["recommended_items"]) >= 1


# ---------------------------------------------------------------------------
# 6. Multiple clothing items
# ---------------------------------------------------------------------------


def test_multiple_clothing_items_recommend_only_missing_pieces():
    response = generate_outfit_recommendation(
        items=[
            OutfitItemInput(category="shirt", color="blue", style="casual"),
            OutfitItemInput(category="jeans", color="black"),
        ],
        occasion="casual outing",
        product_search_provider=_noop_provider(),
    )

    assert "blue shirt" in response.recommendation
    assert "black jeans" in response.recommendation
    categories = {item.category for item in response.recommended_items}
    assert "bottomwear" not in categories
    assert "topwear" not in categories
    assert "footwear" in categories


# ---------------------------------------------------------------------------
# 7. Empty items list validation
# ---------------------------------------------------------------------------


def test_empty_items_list_fails_validation_at_schema_level():
    with pytest.raises(ValidationError) as exc_info:
        OutfitRecommendationRequest(items=[], occasion="casual")

    assert any("items" in str(error).lower() for error in exc_info.value.errors())


def test_outfit_recommendation_api_rejects_empty_items_list():
    response = client.post(
        "/api/v1/outfit-recommendation",
        json={"items": [], "occasion": "casual outing"},
    )

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert any("items" in str(error).lower() for error in detail)


# ---------------------------------------------------------------------------
# 8. API endpoint response schema
# ---------------------------------------------------------------------------


def test_outfit_recommendation_api_returns_expected_response_schema():
    response = client.post(
        "/api/v1/outfit-recommendation",
        json=_shirt_request_payload(),
    )

    assert response.status_code == 200
    payload = response.json()
    assert set(payload.keys()) == {"recommendation", "recommended_items"}
    assert isinstance(payload["recommendation"], str)
    assert payload["recommendation"]
    assert isinstance(payload["recommended_items"], list)
    assert len(payload["recommended_items"]) >= 1

    for item in payload["recommended_items"]:
        assert set(item.keys()) == {"query", "category", "products"}
        assert isinstance(item["query"], str)
        assert item["query"]
        assert isinstance(item["category"], str)
        assert item["category"]
        assert isinstance(item["products"], list)

        for product in item["products"]:
            assert set(product.keys()) == {
                "external_id",
                "title",
                "price",
                "currency",
                "image_url",
                "product_url",
                "seller",
            }

    validated = OutfitRecommendationResponse.model_validate(payload)
    assert validated.recommended_items[0].category == "bottomwear"
    assert validated.recommended_items[1].category == "footwear"


def test_outfit_recommendation_api_returns_expected_shirt_payload():
    response = client.post(
        "/api/v1/outfit-recommendation",
        json=_shirt_request_payload(),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["recommendation"].startswith(
        "For a casual outing, pair your blue shirt"
    )
    assert payload["recommended_items"] == [
        {"query": "beige chinos", "category": "bottomwear", "products": []},
        {"query": "white sneakers", "category": "footwear", "products": []},
    ]


def test_outfit_recommendation_route_is_registered_in_openapi():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/outfit-recommendation" in paths
    assert "post" in paths["/api/v1/outfit-recommendation"]


# ---------------------------------------------------------------------------
# Product search integration
# ---------------------------------------------------------------------------


def test_outfit_recommendation_attaches_products_from_product_search_provider():
    provider = _FakeProductSearchProvider(
        results_by_query={
            "beige chinos": [
                _search_result(external_id="chino-1", title="Beige Chino Pants"),
                _search_result(external_id="chino-2", title="Stretch Beige Chinos"),
            ],
            "white sneakers": [
                _search_result(external_id="sneaker-1", title="White Casual Sneakers"),
            ],
        }
    )

    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="shirt", color="blue", style="casual")],
        occasion="casual outing",
        product_search_provider=provider,
        products_per_recommendation=3,
    )

    assert provider.search_calls == [
        ("beige chinos", 6),
        ("white sneakers", 6),
    ]
    assert len(response.recommended_items[0].products) == 2
    assert response.recommended_items[0].products[0].external_id == "chino-1"
    assert response.recommended_items[0].products[0].currency == "INR"
    assert len(response.recommended_items[1].products) == 1
    assert response.recommended_items[1].products[0].title == "White Casual Sneakers"


def test_outfit_recommendation_limits_products_per_recommendation():
    provider = _FakeProductSearchProvider(
        results_by_query={
            "beige chinos": [
                _search_result(external_id=f"chino-{index}", title=f"Chino {index}")
                for index in range(6)
            ],
            "white sneakers": [],
        }
    )

    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="shirt", color="blue", style="casual")],
        occasion="casual",
        product_search_provider=provider,
        products_per_recommendation=3,
    )

    assert len(response.recommended_items[0].products) == 3


def test_outfit_recommendation_skips_duplicate_products_across_queries():
    provider = _FakeProductSearchProvider(
        results_by_query={
            "beige chinos": [
                _search_result(external_id="shared-1", title="Shared Product"),
                _search_result(external_id="chino-2", title="Unique Chino"),
            ],
            "white sneakers": [
                _search_result(external_id="shared-1", title="Shared Product"),
                _search_result(external_id="sneaker-2", title="Unique Sneaker"),
            ],
        }
    )

    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="shirt", color="blue", style="casual")],
        occasion="casual",
        product_search_provider=provider,
        products_per_recommendation=5,
    )

    assert [product.external_id for product in response.recommended_items[0].products] == [
        "shared-1",
        "chino-2",
    ]
    assert [product.external_id for product in response.recommended_items[1].products] == [
        "sneaker-2",
    ]


def test_outfit_recommendation_handles_failed_product_search_gracefully():
    provider = _FakeProductSearchProvider(
        results_by_query={
            "beige chinos": [
                _search_result(external_id="chino-1", title="Beige Chino Pants"),
            ],
        },
        failing_queries={"white sneakers"},
    )

    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="shirt", color="blue", style="casual")],
        occasion="casual outing",
        product_search_provider=provider,
    )

    assert len(response.recommended_items[0].products) == 1
    assert response.recommended_items[1].products == []
    assert response.recommendation.startswith("For a casual outing, pair your blue shirt")


def test_outfit_recommendation_api_uses_product_search_provider(monkeypatch):
    provider = _FakeProductSearchProvider(
        results_by_query={
            "beige chinos": [
                _search_result(external_id="chino-api-1", title="API Chino"),
            ],
            "white sneakers": [],
        }
    )
    monkeypatch.setattr(
        "app.api.outfit_recommendation.get_product_search_provider",
        lambda: provider,
    )

    response = client.post(
        "/api/v1/outfit-recommendation",
        json=_shirt_request_payload(),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["recommended_items"][0]["products"][0]["external_id"] == "chino-api-1"
    assert payload["recommended_items"][1]["products"] == []


# ---------------------------------------------------------------------------
# Multi-item intelligence
# ---------------------------------------------------------------------------


def test_shirt_and_jeans_does_not_recommend_bottomwear():
    response = generate_outfit_recommendation(
        items=[
            OutfitItemInput(category="shirt", color="blue", style="casual"),
            OutfitItemInput(category="jeans", color="black"),
        ],
        occasion="casual",
        product_search_provider=_noop_provider(),
    )

    categories = {item.category for item in response.recommended_items}
    assert "bottomwear" not in categories
    assert "topwear" not in categories
    assert "footwear" in categories


def test_complete_core_outfit_does_not_recommend_duplicate_core_clothing():
    response = generate_outfit_recommendation(
        items=[
            OutfitItemInput(category="shirt", color="blue", style="casual"),
            OutfitItemInput(category="jeans", color="black"),
            OutfitItemInput(category="sneakers", color="white"),
        ],
        occasion="casual",
        product_search_provider=_noop_provider(),
    )

    categories = {item.category for item in response.recommended_items}
    assert "bottomwear" not in categories
    assert "topwear" not in categories
    assert "footwear" not in categories
    assert categories <= {"accessories", "outerwear"}
    assert "already make a complete" in response.recommendation


def test_tshirt_and_sneakers_recommends_missing_bottomwear():
    response = generate_outfit_recommendation(
        items=[
            OutfitItemInput(category="t-shirt", color="white"),
            OutfitItemInput(category="sneakers", color="white"),
        ],
        occasion="casual",
        product_search_provider=_noop_provider(),
    )

    categories = {item.category for item in response.recommended_items}
    assert "bottomwear" in categories
    assert "topwear" not in categories
    assert "footwear" not in categories


def test_dress_and_heels_does_not_recommend_duplicate_dress_or_footwear():
    response = generate_outfit_recommendation(
        items=[
            OutfitItemInput(category="dress", color="red"),
            OutfitItemInput(category="heels", color="black"),
        ],
        occasion="party",
        product_search_provider=_noop_provider(),
    )

    categories = {item.category for item in response.recommended_items}
    assert "footwear" not in categories
    assert "topwear" not in categories
    assert "bottomwear" not in categories
    assert categories <= {"accessories", "outerwear"}


def test_date_occasion_uses_dedicated_behavior_for_top_only():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="shirt", color="black", style="casual")],
        occasion="date",
        product_search_provider=_noop_provider(),
    )

    categories = [item.category for item in response.recommended_items]
    assert categories == ["bottomwear", "footwear"]
    assert response.recommended_items[0].query == "dark slim jeans"
    assert response.recommended_items[1].query == "stylish casual shoes"
    assert "date" in response.recommendation.lower()


def test_color_aware_recommendation_for_blue_shirt():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="shirt", color="blue", style="casual")],
        occasion="casual",
        product_search_provider=_noop_provider(),
    )

    assert response.recommended_items[0].query == "beige chinos"


def test_color_aware_recommendation_for_black_shirt():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="shirt", color="black", style="casual")],
        occasion="casual",
        product_search_provider=_noop_provider(),
    )

    assert response.recommended_items[0].query == "grey chinos"


def test_unknown_color_falls_back_safely():
    response = generate_outfit_recommendation(
        items=[OutfitItemInput(category="shirt", color="maroon", style="casual")],
        occasion="casual",
        product_search_provider=_noop_provider(),
    )

    assert response.recommended_items[0].query == "beige chinos"
    assert "maroon" in response.recommendation


def test_multiple_tops_do_not_recommend_duplicate_topwear():
    response = generate_outfit_recommendation(
        items=[
            OutfitItemInput(category="shirt", color="blue"),
            OutfitItemInput(category="t-shirt", color="white"),
            OutfitItemInput(category="jeans", color="black"),
        ],
        occasion="casual",
        product_search_provider=_noop_provider(),
    )

    categories = {item.category for item in response.recommended_items}
    assert "topwear" not in categories
    assert "bottomwear" not in categories
    assert "multiple top options" in response.recommendation.lower()


def test_work_outfit_with_core_pieces_recommends_accessory_only():
    response = generate_outfit_recommendation(
        items=[
            OutfitItemInput(category="shirt", color="blue", style="formal"),
            OutfitItemInput(category="trousers", color="black"),
            OutfitItemInput(category="formal shoes", color="brown"),
        ],
        occasion="work",
        product_search_provider=_noop_provider(),
    )

    categories = {item.category for item in response.recommended_items}
    assert categories <= {"accessories", "outerwear"}
    assert "bottomwear" not in categories
    assert "topwear" not in categories
    assert "footwear" not in categories


def test_multi_item_api_returns_expected_schema():
    response = client.post(
        "/api/v1/outfit-recommendation",
        json={
            "items": [
                {"category": "shirt", "color": "blue", "style": "casual"},
                {"category": "jeans", "color": "black"},
            ],
            "occasion": "casual outing",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["recommendation"]
    assert isinstance(payload["recommended_items"], list)
    assert len(payload["recommended_items"]) >= 1


@pytest.mark.parametrize(
    ("category", "expected_group"),
    [
        ("jacket", "outerwear"),
        ("heels", "footwear"),
        ("watch", "accessory"),
        ("clutch", "accessory"),
    ],
)
def test_classify_category_supports_extended_groups(category, expected_group):
    assert classify_category(category).value == expected_group


def test_normalize_occasion_maps_date_night_alias():
    assert normalize_occasion("date night") == "date"


def test_build_missing_suggestions_for_empty_core_with_outerwear_only():
    item = normalize_item(category="jacket", color=None, style=None)
    state = analyze_outfit_state([item])
    suggestions = build_missing_suggestions(state, "casual")

    categories = {suggestion.category for suggestion in suggestions}
    assert categories == {"topwear", "bottomwear", "footwear"}
