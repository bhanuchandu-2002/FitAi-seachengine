"""Rule-based size recommendation using profile measurements and brand size charts."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.user import User
from app.models.user_profile import UserProfile
from app.schemas.size_recommendation import SizeRecommendationResponse
from app.services.brand_size_service import FIT_NOTES, recommend_brand_size, resolve_brand
from app.services.product_service import ProductNotFoundError


class ProfileRequiredError(Exception):
    pass


_SIZE_CHARTS: dict[str, list[tuple[float, float, str]]] = {
    "men": [
        (0, 165, "S"),
        (165, 172, "M"),
        (172, 178, "L"),
        (178, 185, "XL"),
        (185, 999, "XXL"),
    ],
    "women": [
        (0, 158, "S"),
        (158, 164, "M"),
        (164, 170, "L"),
        (170, 176, "XL"),
        (176, 999, "XXL"),
    ],
    "unisex": [
        (0, 162, "S"),
        (162, 168, "M"),
        (168, 174, "L"),
        (174, 180, "XL"),
        (180, 999, "XXL"),
    ],
}

_FOOTWEAR_CHART: dict[str, list[tuple[float, float, str]]] = {
    "men": [
        (0, 165, "7"),
        (165, 172, "8"),
        (172, 178, "9"),
        (178, 185, "10"),
        (185, 999, "11"),
    ],
    "women": [
        (0, 158, "5"),
        (158, 164, "6"),
        (164, 170, "7"),
        (170, 176, "8"),
        (176, 999, "9"),
    ],
    "unisex": [
        (0, 162, "6"),
        (162, 168, "7"),
        (168, 174, "8"),
        (174, 180, "9"),
        (180, 999, "10"),
    ],
}

_BODY_TYPE_ADJUSTMENTS: dict[str, str] = {
    "slim": "Consider sizing down if between sizes.",
    "athletic": "True to size; athletic fits may feel snug at shoulders.",
    "average": "True to size based on your measurements.",
    "curvy": "Consider sizing up for comfort in fitted styles.",
    "plus": "Size up for relaxed fit in structured garments.",
}

_FIT_LABELS = {
    "runs_small": "Snug / runs small",
    "true_to_size": "True to size",
    "runs_large": "Relaxed / runs large",
}


def _normalize_gender(gender: str | None) -> str:
    value = (gender or "unisex").strip().lower()
    if value in {"male", "man", "men", "m"}:
        return "men"
    if value in {"female", "woman", "women", "f"}:
        return "women"
    return "unisex"


def _normalize_category(category: str | None, subcategory: str | None) -> str:
    text = f"{category or ''} {subcategory or ''}".lower()
    if any(token in text for token in ("shoe", "footwear", "sneaker", "boot")):
        return "footwear"
    if any(token in text for token in ("bottom", "jean", "pant", "trouser", "short")):
        return "bottoms"
    if any(token in text for token in ("dress", "gown")):
        return "dresses"
    if any(token in text for token in ("top", "shirt", "tee", "blouse", "jacket", "outer")):
        return "tops"
    return "tops"


def _size_from_height(chart: list[tuple[float, float, str]], height_cm: float) -> str:
    for low, high, size in chart:
        if low <= height_cm < high:
            return size
    return chart[-1][2]


def _bmi_adjustment(height_cm: float, weight_kg: float) -> int:
    height_m = height_cm / 100
    bmi = weight_kg / (height_m * height_m)
    if bmi < 18.5:
        return -1
    if bmi > 27:
        return 1
    return 0


def _apply_size_step(size: str, step: int, category_group: str) -> str:
    if step == 0:
        return size

    if category_group == "footwear":
        try:
            numeric = int(size)
            return str(max(4, numeric + step))
        except ValueError:
            return size

    order = ["XS", "S", "M", "L", "XL", "XXL"]
    if size not in order:
        return size
    index = order.index(size) + step
    index = max(0, min(index, len(order) - 1))
    return order[index]


def _estimate_measurements(profile: UserProfile, gender_key: str) -> tuple[float, float, float, float]:
    """Returns chest, waist, hip, shoulder in cm. Prefers body-scan values when present."""
    if profile.chest_cm is not None and profile.waist_cm is not None and profile.hip_cm is not None:
        shoulder = float(profile.shoulder_cm) if profile.shoulder_cm is not None else float(profile.chest_cm) * 0.45
        return (
            float(profile.chest_cm),
            float(profile.waist_cm),
            float(profile.hip_cm),
            round(shoulder, 1),
        )

    height_cm = float(profile.height_cm or 170)
    weight_kg = float(profile.weight_kg) if profile.weight_kg is not None else None
    body_type = (profile.body_type or "average").strip().lower()

    if gender_key == "women":
        chest_cm = height_cm * 0.51
        waist_cm = height_cm * 0.38
        hip_cm = height_cm * 0.54
        shoulder_cm = height_cm * 0.23
    else:
        chest_cm = height_cm * 0.54
        waist_cm = height_cm * 0.40
        hip_cm = height_cm * 0.50
        shoulder_cm = height_cm * 0.25

    if weight_kg is not None:
        if weight_kg > 75:
            chest_cm += 2
            waist_cm += 3
            hip_cm += 2
            shoulder_cm += 1
        elif weight_kg < 55:
            chest_cm -= 2
            waist_cm -= 2
            hip_cm -= 1
            shoulder_cm -= 1

    if body_type == "slim":
        chest_cm -= 2
        waist_cm -= 2
        shoulder_cm -= 1
    elif body_type in {"curvy", "plus"}:
        chest_cm += 2
        waist_cm += 3
        hip_cm += 3
    elif body_type == "athletic":
        chest_cm += 1
        shoulder_cm += 1.5

    if profile.shoulder_cm is not None:
        shoulder_cm = float(profile.shoulder_cm)

    return round(chest_cm, 1), round(waist_cm, 1), round(hip_cm, 1), round(shoulder_cm, 1)


def _shoulder_range_from_chest(chest_min: float | None, chest_max: float | None) -> tuple[float | None, float | None]:
    if chest_min is None or chest_max is None:
        return None, None
    return round(float(chest_min) * 0.45, 1), round(float(chest_max) * 0.45, 1)


def _comparison_row(
    label: str,
    user_value: float | None,
    garment_min: float | None,
    garment_max: float | None,
) -> dict:
    garment_mid = None
    if garment_min is not None and garment_max is not None:
        garment_mid = round((float(garment_min) + float(garment_max)) / 2, 1)
    delta = None
    fit = "unknown"
    if user_value is not None and garment_min is not None and garment_max is not None:
        if float(garment_min) <= user_value <= float(garment_max):
            fit = "match"
            delta = 0.0
        elif user_value < float(garment_min):
            fit = "garment_larger"
            delta = round(float(garment_min) - user_value, 1)
        else:
            fit = "user_larger"
            delta = round(user_value - float(garment_max), 1)
    return {
        "label": label,
        "user_cm": user_value,
        "garment_min_cm": float(garment_min) if garment_min is not None else None,
        "garment_max_cm": float(garment_max) if garment_max is not None else None,
        "garment_mid_cm": garment_mid,
        "delta_cm": delta,
        "fit": fit,
    }


def _confidence_score(
    profile: UserProfile,
    category_group: str,
    *,
    used_brand_chart: bool,
) -> float:
    score = 45.0
    if profile.height_cm is not None:
        score += 20.0
    if profile.weight_kg is not None:
        score += 15.0
    if profile.gender:
        score += 10.0
    if profile.body_type:
        score += 10.0
    if profile.preferred_size:
        score += 5.0
    if profile.chest_cm is not None:
        score += 10.0
    if used_brand_chart:
        score += 12.0
    if category_group == "footwear":
        score -= 5.0
    return round(min(score, 96.0), 2)


def _build_recommendation(
    db: Session,
    *,
    product: Product,
    profile: UserProfile,
    is_personalized: bool,
) -> SizeRecommendationResponse:
    gender_key = _normalize_gender(profile.gender or product.gender)
    category_group = _normalize_category(product.category, product.subcategory)
    height_cm = float(profile.height_cm or 170)
    chest_cm, waist_cm, hip_cm, shoulder_cm = _estimate_measurements(profile, gender_key)
    scanned = profile.chest_cm is not None

    fit_notes: list[str] = []
    brand_name: str | None = None
    brand_slug: str | None = None
    fit_label: str | None = None
    brand_fit_note: str | None = None
    used_brand_chart = False
    recommended_size: str
    brand_entry = None
    measurement_comparison: list[dict] = []
    garment_measurements: dict[str, float | None] | None = None

    brand = resolve_brand(db, product.brand)
    if brand is not None and category_group != "footwear":
        brand_entry = recommend_brand_size(
            brand,
            gender=gender_key,
            category=category_group,
            chest_cm=chest_cm if category_group in {"tops", "dresses"} else None,
            waist_cm=waist_cm,
            hip_cm=hip_cm if category_group in {"bottoms", "dresses"} else None,
            shoulder_cm=shoulder_cm if category_group in {"tops", "dresses", "outerwear"} else None,
        )

    if brand_entry is not None:
        used_brand_chart = True
        recommended_size = brand_entry.size_label
        brand_name = brand.name
        brand_slug = brand.slug
        fit_label = _FIT_LABELS.get(brand.fit_tendency)
        brand_fit_note = FIT_NOTES.get(brand.fit_tendency)
        source = "body scan" if scanned else "estimated"
        fit_notes.append(
            f"Matched to {brand.name}'s size chart using your {source} measurements "
            f"(shoulder {shoulder_cm:.0f} cm · chest {chest_cm:.0f} cm)."
        )
        if brand.fit_tendency == "runs_small":
            fit_notes.append("This brand runs small — consider sizing up if you prefer a relaxed fit.")
        elif brand.fit_tendency == "runs_large":
            fit_notes.append("This brand runs large — consider sizing down for a slimmer fit.")

        shoulder_min = _to_optional_float(getattr(brand_entry, "shoulder_cm_min", None))
        shoulder_max = _to_optional_float(getattr(brand_entry, "shoulder_cm_max", None))
        if shoulder_min is None or shoulder_max is None:
            shoulder_min, shoulder_max = _shoulder_range_from_chest(
                _to_optional_float(brand_entry.chest_cm_min),
                _to_optional_float(brand_entry.chest_cm_max),
            )

        measurement_comparison = [
            _comparison_row(
                "Shoulder",
                shoulder_cm,
                shoulder_min,
                shoulder_max,
            ),
            _comparison_row(
                "Chest",
                chest_cm,
                _to_optional_float(brand_entry.chest_cm_min),
                _to_optional_float(brand_entry.chest_cm_max),
            ),
            _comparison_row(
                "Waist",
                waist_cm,
                _to_optional_float(brand_entry.waist_cm_min),
                _to_optional_float(brand_entry.waist_cm_max),
            ),
            _comparison_row(
                "Hip",
                hip_cm,
                _to_optional_float(brand_entry.hip_cm_min),
                _to_optional_float(brand_entry.hip_cm_max),
            ),
        ]
        garment_measurements = {
            "shoulder_min_cm": shoulder_min,
            "shoulder_max_cm": shoulder_max,
            "chest_min_cm": _to_optional_float(brand_entry.chest_cm_min),
            "chest_max_cm": _to_optional_float(brand_entry.chest_cm_max),
            "waist_min_cm": _to_optional_float(brand_entry.waist_cm_min),
            "waist_max_cm": _to_optional_float(brand_entry.waist_cm_max),
            "hip_min_cm": _to_optional_float(brand_entry.hip_cm_min),
            "hip_max_cm": _to_optional_float(brand_entry.hip_cm_max),
        }

        shoulder_row = measurement_comparison[0]
        if shoulder_row["fit"] == "match":
            fit_notes.append(
                f"Your shoulder ({shoulder_cm:.0f} cm) matches this garment's shoulder range "
                f"({shoulder_min:.0f}–{shoulder_max:.0f} cm)."
            )
        elif shoulder_row["fit"] == "user_larger" and shoulder_max is not None:
            fit_notes.append(
                f"Your shoulder ({shoulder_cm:.0f} cm) is wider than this size's shoulder "
                f"({shoulder_max:.0f} cm) — consider sizing up."
            )
        elif shoulder_row["fit"] == "garment_larger" and shoulder_min is not None:
            fit_notes.append(
                f"Your shoulder ({shoulder_cm:.0f} cm) is narrower than this size's shoulder "
                f"({shoulder_min:.0f} cm) — fit may be roomy at the shoulders."
            )
    else:
        if category_group == "footwear":
            chart = _FOOTWEAR_CHART[gender_key]
            size_label = "shoe size"
        else:
            chart = _SIZE_CHARTS[gender_key]
            size_label = "clothing size"

        recommended_size = _size_from_height(chart, height_cm)

        if profile.weight_kg is not None:
            adjustment = _bmi_adjustment(height_cm, float(profile.weight_kg))
            if adjustment != 0:
                recommended_size = _apply_size_step(recommended_size, adjustment, category_group)
                fit_notes.append("Adjusted based on your height-to-weight ratio.")

        if profile.preferred_size and category_group != "footwear":
            preferred = profile.preferred_size.strip().upper()
            if preferred:
                recommended_size = preferred
                fit_notes.append("Uses your saved preferred clothing size.")

        if product.brand and not used_brand_chart:
            fit_notes.append(
                f"No dedicated size chart for {product.brand} yet — using generic FitAI sizing."
            )

        explanation = (
            f"Based on your height ({height_cm:.0f} cm) and profile, "
            f"we recommend {size_label} {recommended_size} for this {product.category} item."
        )
        confidence = _confidence_score(profile, category_group, used_brand_chart=False)
        if scanned:
            confidence = min(96.0, confidence + 8.0)
        if profile.body_type:
            body_note = _BODY_TYPE_ADJUSTMENTS.get(profile.body_type.strip().lower())
            if body_note:
                fit_notes.append(body_note)

        return SizeRecommendationResponse(
            product_id=product.id,
            recommended_size=recommended_size,
            confidence_score=confidence,
            explanation=explanation,
            fit_notes=fit_notes,
            brand_name=brand_name,
            brand_slug=brand_slug,
            fit_label=fit_label,
            brand_fit_note=brand_fit_note,
            used_brand_chart=used_brand_chart,
            is_personalized=is_personalized,
            user_measurements={
                "height_cm": height_cm,
                "shoulder_cm": shoulder_cm,
                "chest_cm": chest_cm,
                "waist_cm": waist_cm,
                "hip_cm": hip_cm,
            },
            garment_measurements=None,
            measurement_comparison=[],
        )

    explanation = (
        f"For {brand_name}, we recommend size {recommended_size} for this {product.category} item "
        f"based on your shoulder {shoulder_cm:.0f} cm, chest {chest_cm:.0f} cm, and waist {waist_cm:.0f} cm."
    )
    confidence = _confidence_score(profile, category_group, used_brand_chart=True)
    if scanned:
        confidence = min(96.0, confidence + 8.0)

    if profile.body_type:
        body_note = _BODY_TYPE_ADJUSTMENTS.get(profile.body_type.strip().lower())
        if body_note:
            fit_notes.append(body_note)

    return SizeRecommendationResponse(
        product_id=product.id,
        recommended_size=recommended_size,
        confidence_score=confidence,
        explanation=explanation,
        fit_notes=fit_notes,
        brand_name=brand_name,
        brand_slug=brand_slug,
        fit_label=fit_label,
        brand_fit_note=brand_fit_note,
        used_brand_chart=used_brand_chart,
        is_personalized=is_personalized,
        user_measurements={
            "height_cm": height_cm,
            "shoulder_cm": shoulder_cm,
            "chest_cm": chest_cm,
            "waist_cm": waist_cm,
            "hip_cm": hip_cm,
        },
        garment_measurements=garment_measurements,
        measurement_comparison=measurement_comparison,
    )


def _to_optional_float(value: float | None) -> float | None:
    if value is None:
        return None
    return float(value)


def _default_preview_profile(gender: str | None = None) -> UserProfile:
    return UserProfile(
        gender=gender or "male",
        height_cm=175,
        weight_kg=72,
        body_type="athletic",
    )


def _profile_from_request(
    user_profile: UserProfile | None,
    *,
    gender: str | None = None,
    height_cm: float | None = None,
    weight_kg: float | None = None,
    body_type: str | None = None,
) -> tuple[UserProfile, bool]:
    if user_profile is not None and user_profile.height_cm is not None:
        return user_profile, True

    if height_cm is not None:
        return UserProfile(
            gender=gender or (user_profile.gender if user_profile else "male"),
            height_cm=height_cm,
            weight_kg=weight_kg,
            body_type=body_type or "average",
        ), False

    return _default_preview_profile(gender), False


def recommend_size(
    db: Session,
    user: User,
    product_id: UUID,
) -> SizeRecommendationResponse:
    product = db.scalar(select(Product).where(Product.id == product_id))
    if product is None:
        raise ProductNotFoundError()

    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if profile is None or profile.height_cm is None:
        raise ProfileRequiredError()

    return _build_recommendation(db, product=product, profile=profile, is_personalized=True)


def recommend_size_preview(
    db: Session,
    product_id: UUID,
    user: User | None = None,
) -> SizeRecommendationResponse:
    product = db.scalar(select(Product).where(Product.id == product_id))
    if product is None:
        raise ProductNotFoundError()

    user_profile = None
    if user is not None:
        user_profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))

    profile, is_personalized = _profile_from_request(
        user_profile,
        gender=product.gender,
    )
    return _build_recommendation(db, product=product, profile=profile, is_personalized=is_personalized)


def estimate_size_from_attributes(
    db: Session,
    *,
    brand: str | None,
    category: str | None,
    subcategory: str | None,
    gender: str | None,
    height_cm: float | None = None,
    weight_kg: float | None = None,
    body_type: str | None = None,
    user: User | None = None,
) -> SizeRecommendationResponse:
    user_profile = None
    if user is not None:
        user_profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))

    profile, is_personalized = _profile_from_request(
        user_profile,
        gender=gender,
        height_cm=height_cm,
        weight_kg=weight_kg,
        body_type=body_type,
    )

    pseudo_product = Product(
        title=f"{brand or 'Item'} {category or 'top'}",
        brand=brand,
        category=category or "tops",
        subcategory=subcategory,
        gender=gender or profile.gender,
        price=0,
        currency="inr",
        product_url="https://fitai.local/preview",
        source="preview",
    )
    return _build_recommendation(
        db,
        product=pseudo_product,
        profile=profile,
        is_personalized=is_personalized,
    )
