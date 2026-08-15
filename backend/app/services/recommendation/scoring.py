from dataclasses import dataclass

from app.models.product import Product
from app.models.user_profile import UserProfile

# Scoring weights (total = 100)
BUDGET_WEIGHT = 30.0
BRAND_WEIGHT = 20.0
STYLE_WEIGHT = 20.0
GENDER_WEIGHT = 10.0
RATING_WEIGHT = 20.0

SLIGHT_BUDGET_TOLERANCE = 0.20  # 20% beyond range = partial budget points


@dataclass
class ProductScore:
    score: float
    reasons: list[str]


def _normalize(value: str | None) -> str:
    return value.strip().lower() if value else ""


def _score_budget(profile: UserProfile, product: Product) -> tuple[float, list[str]]:
    price = float(product.price)
    budget_min = float(profile.budget_min) if profile.budget_min is not None else None
    budget_max = float(profile.budget_max) if profile.budget_max is not None else None

    if budget_min is None and budget_max is None:
        return BUDGET_WEIGHT, []

    if budget_min is not None and budget_max is not None:
        if budget_min <= price <= budget_max:
            return BUDGET_WEIGHT, ["Within your budget"]

        range_size = max(budget_max - budget_min, 1.0)
        if price < budget_min:
            distance = budget_min - price
        else:
            distance = price - budget_max

        if distance <= range_size * SLIGHT_BUDGET_TOLERANCE:
            return BUDGET_WEIGHT / 2, ["Close to your budget range"]

        return 0.0, []

    if budget_min is not None:
        if price >= budget_min:
            return BUDGET_WEIGHT, ["Within your budget"]
        distance = budget_min - price
        tolerance = budget_min * SLIGHT_BUDGET_TOLERANCE
        if distance <= tolerance:
            return BUDGET_WEIGHT / 2, ["Close to your budget range"]
        return 0.0, []

    if budget_max is not None:
        if price <= budget_max:
            return BUDGET_WEIGHT, ["Within your budget"]
        distance = price - budget_max
        tolerance = budget_max * SLIGHT_BUDGET_TOLERANCE
        if distance <= tolerance:
            return BUDGET_WEIGHT / 2, ["Close to your budget range"]
        return 0.0, []

    return BUDGET_WEIGHT, []


def _score_brand(profile: UserProfile, product: Product) -> tuple[float, list[str]]:
    preferred_brands = profile.preferred_brands or []
    if not preferred_brands:
        return BRAND_WEIGHT, []

    product_brand = _normalize(product.brand)
    if not product_brand:
        return 0.0, []

    for brand in preferred_brands:
        if _normalize(brand) == product_brand:
            return BRAND_WEIGHT, ["Matches your preferred brand"]

    return 0.0, []


def _score_style(profile: UserProfile, product: Product) -> tuple[float, list[str]]:
    preferred_styles = profile.preferred_styles or []
    if not preferred_styles:
        return STYLE_WEIGHT, []

    searchable_text = " ".join(
        filter(
            None,
            [
                product.category,
                product.subcategory,
                product.title,
                product.description,
            ],
        )
    ).lower()

    for style in preferred_styles:
        normalized_style = _normalize(style)
        if normalized_style and normalized_style in searchable_text:
            return STYLE_WEIGHT, ["Matches your preferred style"]

    return 0.0, []


def _genders_compatible(user_gender: str, product_gender: str) -> bool:
    user = _normalize(user_gender)
    product = _normalize(product_gender)

    if user == product:
        return True
    if product in {"unisex", "all"} or user in {"unisex", "all"}:
        return True

    return False


def _score_gender(profile: UserProfile, product: Product) -> tuple[float, list[str]]:
    user_gender = profile.gender
    product_gender = product.gender

    if not user_gender:
        return GENDER_WEIGHT, []

    if not product_gender:
        return GENDER_WEIGHT, []

    if _genders_compatible(user_gender, product_gender):
        return GENDER_WEIGHT, ["Matches your gender preference"]

    return 0.0, []


def _score_rating(product: Product) -> tuple[float, list[str]]:
    if product.rating is None:
        return 0.0, []

    rating = float(product.rating)
    normalized = (rating / 5.0) * RATING_WEIGHT
    reasons: list[str] = []
    if rating >= 4.0:
        reasons.append("Highly rated")

    return normalized, reasons


def score_product(profile: UserProfile, product: Product) -> ProductScore:
    """Score a product from 0 to 100 based on profile compatibility."""
    total_score = 0.0
    reasons: list[str] = []

    budget_score, budget_reasons = _score_budget(profile, product)
    brand_score, brand_reasons = _score_brand(profile, product)
    style_score, style_reasons = _score_style(profile, product)
    gender_score, gender_reasons = _score_gender(profile, product)
    rating_score, rating_reasons = _score_rating(product)

    total_score += budget_score + brand_score + style_score + gender_score + rating_score
    reasons.extend(budget_reasons + brand_reasons + style_reasons + gender_reasons + rating_reasons)

    return ProductScore(score=round(min(total_score, 100.0), 2), reasons=reasons)
