import uuid

from app.models.product import Product
from app.models.product_interaction import InteractionType, ProductInteraction
from app.models.user_profile import UserProfile
from app.services.recommendation.behavior_scoring import (
    NEUTRAL_BEHAVIOR_SCORE,
    REASON_CLICKED_SIMILAR,
    REASON_LIKE_SIMILAR,
    PROFILE_SCORE_WEIGHT,
    BEHAVIOR_SCORE_WEIGHT,
    build_behavior_context,
    combine_scores,
    score_product_behavior,
)
from app.services.recommendation.scoring import score_product


def _product(
    *,
    brand: str = "Nike",
    category: str = "tops",
    title: str = "Test Product",
    price: float = 2000.0,
    gender: str = "male",
    rating: float = 4.5,
) -> Product:
    return Product(
        id=uuid.uuid4(),
        title=title,
        brand=brand,
        category=category,
        gender=gender,
        price=price,
        currency="INR",
        rating=rating,
        product_url="https://example.com/product",
        source="mock",
        is_active=True,
    )


def _interaction(
    product: Product,
    interaction_type: InteractionType,
) -> tuple[ProductInteraction, Product]:
    return (
        ProductInteraction(
            id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            product_id=product.id,
            interaction_type=interaction_type,
        ),
        product,
    )


def _profile(**overrides) -> UserProfile:
    defaults = {
        "id": uuid.uuid4(),
        "user_id": uuid.uuid4(),
        "gender": "male",
        "preferred_styles": ["casual"],
        "preferred_brands": ["Nike"],
        "budget_min": 1000.0,
        "budget_max": 5000.0,
    }
    defaults.update(overrides)
    return UserProfile(**defaults)


def test_cold_start_behavior_score_is_neutral():
    context = build_behavior_context([])
    product = _product()

    result = score_product_behavior(context, product)

    assert result.score == NEUTRAL_BEHAVIOR_SCORE
    assert result.reasons == []


def test_cold_start_preserves_v1_ranking_order():
    profile = _profile()
    products = [
        _product(brand="Nike", title="Nike A", rating=4.8),
        _product(brand="Adidas", title="Adidas B", rating=3.5),
    ]
    context = build_behavior_context([])

    combined = []
    for product in products:
        v1 = score_product(profile, product)
        behavior = score_product_behavior(context, product)
        combined.append(
            (
                product.title,
                combine_scores(v1.score, behavior.score),
                v1.score,
            )
        )

    combined.sort(key=lambda item: item[1], reverse=True)
    v1_only = sorted(products, key=lambda p: score_product(profile, p).score, reverse=True)

    assert combined[0][0] == v1_only[0].title
    assert combined[1][0] == v1_only[1].title
    assert all(0 <= item[1] <= 100 for item in combined)


def test_liked_brand_boosts_similar_products():
    nike_shirt = _product(brand="Nike", category="tops", title="Nike Shirt")
    nike_shoes = _product(brand="Nike", category="footwear", title="Nike Shoes")
    adidas = _product(brand="Adidas", category="accessories", title="Adidas Cap")

    interactions = [
        _interaction(nike_shirt, InteractionType.like),
        _interaction(nike_shoes, InteractionType.like),
    ]
    context = build_behavior_context(interactions)

    nike_result = score_product_behavior(
        context,
        _product(brand="Nike", category="bottoms", title="Nike Pants"),
    )
    adidas_result = score_product_behavior(context, adidas)

    assert nike_result.score > NEUTRAL_BEHAVIOR_SCORE
    assert adidas_result.score == NEUTRAL_BEHAVIOR_SCORE
    assert REASON_LIKE_SIMILAR in nike_result.reasons


def test_disliked_category_reduces_behavior_score():
    formal_shirt = _product(brand="BrandA", category="formal shirts", title="Formal 1")
    casual_shirt = _product(brand="BrandB", category="tops", title="Casual 1")

    interactions = [
        _interaction(formal_shirt, InteractionType.dislike),
        _interaction(
            _product(brand="BrandC", category="formal shirts", title="Formal 2"),
            InteractionType.dislike,
        ),
    ]
    context = build_behavior_context(interactions)

    formal_score = score_product_behavior(
        context,
        _product(brand="BrandD", category="formal shirts"),
    ).score
    casual_score = score_product_behavior(context, casual_shirt).score

    assert formal_score < NEUTRAL_BEHAVIOR_SCORE
    assert casual_score == NEUTRAL_BEHAVIOR_SCORE


def test_clicked_brand_adds_positive_signal_and_reason():
    clicked_product = _product(brand="Puma", category="footwear", title="Puma Runner")
    interactions = [
        _interaction(clicked_product, InteractionType.click),
        _interaction(
            _product(brand="Puma", category="footwear", title="Puma Trainer"),
            InteractionType.click,
        ),
    ]
    context = build_behavior_context(interactions)

    result = score_product_behavior(context, _product(brand="Puma", category="footwear"))

    assert result.score > NEUTRAL_BEHAVIOR_SCORE
    assert REASON_CLICKED_SIMILAR in result.reasons


def test_mixed_behavior_affects_final_score():
    profile = _profile(preferred_brands=["Adidas"])
    liked_nike = _product(brand="Nike", category="tops", title="Nike Top", rating=4.0)
    adidas = _product(brand="Adidas", category="tops", title="Adidas Top", rating=4.0)

    context = build_behavior_context(
        [
            _interaction(liked_nike, InteractionType.like),
            _interaction(liked_nike, InteractionType.like),
            _interaction(
                _product(brand="BrandX", category="formal shirts"),
                InteractionType.dislike,
            ),
        ]
    )

    nike_final = combine_scores(
        score_product(profile, liked_nike).score,
        score_product_behavior(context, liked_nike).score,
    )
    adidas_final = combine_scores(
        score_product(profile, adidas).score,
        score_product_behavior(context, adidas).score,
    )

    assert nike_final != adidas_final
    assert 0 <= nike_final <= 100
    assert 0 <= adidas_final <= 100


def test_combine_scores_stays_within_bounds():
    assert combine_scores(0, 0) == 0
    assert combine_scores(100, 100) == 100
    assert combine_scores(120, 120) == 100
    assert combine_scores(-10, -10) == 0

    weighted = combine_scores(80, 60)
    expected = round(80 * PROFILE_SCORE_WEIGHT + 60 * BEHAVIOR_SCORE_WEIGHT, 2)
    assert weighted == expected


def test_no_false_behavior_reason_without_history():
    context = build_behavior_context(
        [_interaction(_product(brand="Nike"), InteractionType.like)]
    )
    result = score_product_behavior(context, _product(brand="Adidas", category="bottoms"))

    assert REASON_LIKE_SIMILAR not in result.reasons
    assert REASON_CLICKED_SIMILAR not in result.reasons
