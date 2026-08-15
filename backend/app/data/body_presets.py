"""Catalog of body shapes × shoulder builds, scaled by height.

Height is independent of shoulder width: a short person can have broad
shoulders, a tall person can have a narrow frame, etc.
"""

from __future__ import annotations

from typing import Any

# Base ratios vs height for an "average" adult (men / women).
_MEN_BASE = {
    "shoulder": 0.247,
    "chest": 0.545,
    "waist": 0.445,
    "hip": 0.530,
}
_WOMEN_BASE = {
    "shoulder": 0.225,
    "chest": 0.520,
    "waist": 0.400,
    "hip": 0.560,
}

# Multipliers on the average frame. Shoulders can be overridden separately.
BODY_SHAPES: list[dict[str, Any]] = [
    {
        "id": "slim",
        "label": "Slim",
        "hint": "Narrow frame, lighter chest and waist",
        "genders": ["men", "women"],
        "m": {"shoulder": 0.90, "chest": 0.90, "waist": 0.88, "hip": 0.90},
        "size_bias": -1,
    },
    {
        "id": "average",
        "label": "Average",
        "hint": "Balanced shoulders, chest, waist, and hips",
        "genders": ["men", "women"],
        "m": {"shoulder": 1.00, "chest": 1.00, "waist": 1.00, "hip": 1.00},
        "size_bias": 0,
    },
    {
        "id": "athletic",
        "label": "Athletic",
        "hint": "V-taper: stronger chest, tighter waist",
        "genders": ["men", "women"],
        "m": {"shoulder": 1.08, "chest": 1.06, "waist": 0.94, "hip": 0.98},
        "size_bias": 0,
    },
    {
        "id": "rectangle",
        "label": "Rectangle",
        "hint": "Shoulders, waist, and hips similar width",
        "genders": ["men", "women"],
        "m": {"shoulder": 1.00, "chest": 0.98, "waist": 1.04, "hip": 1.00},
        "size_bias": 0,
    },
    {
        "id": "inverted_triangle",
        "label": "Inverted triangle",
        "hint": "Broader shoulders, narrower hips — even if you are not tall",
        "genders": ["men", "women"],
        "m": {"shoulder": 1.12, "chest": 1.08, "waist": 0.96, "hip": 0.90},
        "size_bias": 0,
    },
    {
        "id": "triangle",
        "label": "Triangle / pear",
        "hint": "Narrower shoulders, fuller hips",
        "genders": ["men", "women"],
        "m": {"shoulder": 0.90, "chest": 0.96, "waist": 1.02, "hip": 1.12},
        "size_bias": 0,
    },
    {
        "id": "stocky",
        "label": "Stocky",
        "hint": "Shorter-looking thick torso — wide even at lower heights",
        "genders": ["men", "women"],
        "m": {"shoulder": 1.10, "chest": 1.10, "waist": 1.12, "hip": 1.08},
        "size_bias": 1,
    },
    {
        "id": "plus",
        "label": "Full / plus",
        "hint": "Larger chest, waist, and hip all around",
        "genders": ["men", "women"],
        "m": {"shoulder": 1.08, "chest": 1.16, "waist": 1.20, "hip": 1.16},
        "size_bias": 1,
    },
    {
        "id": "hourglass",
        "label": "Hourglass",
        "hint": "Balanced shoulders and hips with a defined waist",
        "genders": ["women"],
        "m": {"shoulder": 1.02, "chest": 1.04, "waist": 0.88, "hip": 1.08},
        "size_bias": 0,
    },
    {
        "id": "apple",
        "label": "Apple",
        "hint": "Fuller midsection, moderate hips",
        "genders": ["men", "women"],
        "m": {"shoulder": 1.02, "chest": 1.10, "waist": 1.16, "hip": 1.04},
        "size_bias": 1,
    },
]

SHOULDER_BUILDS: list[dict[str, Any]] = [
    {
        "id": "extra_narrow",
        "label": "Extra-narrow shoulders",
        "hint": "Very slim shoulder line, independent of height",
        "factor": 0.80,
    },
    {
        "id": "narrow",
        "label": "Narrow shoulders",
        "hint": "Shoulder width below average for your height",
        "factor": 0.88,
    },
    {
        "id": "regular",
        "label": "Regular shoulders",
        "hint": "Typical shoulder width for your height",
        "factor": 1.00,
    },
    {
        "id": "broad",
        "label": "Broad shoulders",
        "hint": "Wide shoulders even if you are not tall",
        "factor": 1.14,
    },
    {
        "id": "extra_broad",
        "label": "Extra-broad shoulders",
        "hint": "Very wide shoulders on any height",
        "factor": 1.24,
    },
]


def _normalize_gender(gender: str | None) -> str:
    value = (gender or "men").strip().lower()
    if value in {"female", "woman", "women", "f"}:
        return "women"
    return "men"


def _size_from_chest(chest_cm: float, gender_key: str) -> str:
    if gender_key == "women":
        if chest_cm < 84:
            return "S"
        if chest_cm < 90:
            return "M"
        if chest_cm < 96:
            return "L"
        if chest_cm < 102:
            return "XL"
        return "XXL"
    if chest_cm < 90:
        return "S"
    if chest_cm < 98:
        return "M"
    if chest_cm < 106:
        return "L"
    if chest_cm < 114:
        return "XL"
    return "XXL"


def _apply_size_bias(size: str, bias: int) -> str:
    order = ["S", "M", "L", "XL", "XXL"]
    if size not in order or bias == 0:
        return size
    index = max(0, min(len(order) - 1, order.index(size) + bias))
    return order[index]


def get_shape(shape_id: str) -> dict[str, Any] | None:
    key = (shape_id or "").strip().lower()
    return next((item for item in BODY_SHAPES if item["id"] == key), None)


def get_shoulder(shoulder_id: str) -> dict[str, Any] | None:
    key = (shoulder_id or "regular").strip().lower()
    return next((item for item in SHOULDER_BUILDS if item["id"] == key), None)


def measurements_for_preset(
    *,
    height_cm: float,
    gender: str | None,
    shape_id: str,
    shoulder_id: str = "regular",
) -> dict[str, Any]:
    gender_key = _normalize_gender(gender)
    shape = get_shape(shape_id)
    shoulder = get_shoulder(shoulder_id)
    if shape is None:
        raise ValueError(f"Unknown body shape: {shape_id}")
    if shoulder is None:
        raise ValueError(f"Unknown shoulder build: {shoulder_id}")
    if gender_key not in shape["genders"]:
        raise ValueError(f"{shape['label']} is not available for {gender_key}.")

    base = _WOMEN_BASE if gender_key == "women" else _MEN_BASE
    m = shape["m"]
    height = float(height_cm)

    shoulder_cm = round(height * base["shoulder"] * m["shoulder"] * float(shoulder["factor"]), 1)
    chest_cm = round(height * base["chest"] * m["chest"], 1)
    waist_cm = round(height * base["waist"] * m["waist"], 1)
    hip_cm = round(height * base["hip"] * m["hip"], 1)

    size = _apply_size_bias(_size_from_chest(chest_cm, gender_key), int(shape["size_bias"]))

    return {
        "shape_id": shape["id"],
        "shape_label": shape["label"],
        "shoulder_id": shoulder["id"],
        "shoulder_label": shoulder["label"],
        "gender": gender_key,
        "height_cm": round(height, 1),
        "shoulder_cm": shoulder_cm,
        "chest_cm": chest_cm,
        "waist_cm": waist_cm,
        "hip_cm": hip_cm,
        "preferred_size": size,
        "hint": f"{shape['hint']} · {shoulder['hint']}",
    }


def list_presets(*, height_cm: float, gender: str | None) -> dict[str, Any]:
    gender_key = _normalize_gender(gender)
    shapes = []
    for shape in BODY_SHAPES:
        if gender_key not in shape["genders"]:
            continue
        # Default regular shoulders for the shape card; UI can still mix shoulders.
        measures = measurements_for_preset(
            height_cm=height_cm,
            gender=gender_key,
            shape_id=shape["id"],
            shoulder_id="regular",
        )
        shapes.append(
            {
                "id": shape["id"],
                "label": shape["label"],
                "hint": shape["hint"],
                "measurements": {
                    "shoulder_cm": measures["shoulder_cm"],
                    "chest_cm": measures["chest_cm"],
                    "waist_cm": measures["waist_cm"],
                    "hip_cm": measures["hip_cm"],
                    "preferred_size": measures["preferred_size"],
                },
            }
        )

    shoulders = [
        {
            "id": item["id"],
            "label": item["label"],
            "hint": item["hint"],
            "factor": item["factor"],
        }
        for item in SHOULDER_BUILDS
    ]

    return {
        "gender": gender_key,
        "height_cm": round(float(height_cm), 1),
        "shapes": shapes,
        "shoulders": shoulders,
        "note": (
            "Height, body shape, and shoulder width are chosen separately. "
            "Example: 165 cm + inverted triangle + broad shoulders."
        ),
    }
