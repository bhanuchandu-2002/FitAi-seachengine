import re
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.data.brand_size_online_seed import BRAND_SIZE_ONLINE_DATA
from app.data.brand_size_seed import BRAND_SIZE_SEED_DATA
from app.models.brand import Brand, BrandSizeEntry
from app.schemas.brand_size import (
    BrandCreate,
    BrandListResponse,
    BrandResponse,
    BrandSeedResponse,
    BrandSizeChartResponse,
    BrandSizeEntryResponse,
)


class BrandNotFoundError(Exception):
    pass


FIT_NOTES = {
    "runs_small": "This brand typically runs small — consider sizing up for comfort.",
    "true_to_size": "This brand is generally true to size for the listed measurements.",
    "runs_large": "This brand typically runs large — consider sizing down for a slimmer fit.",
}


def slugify_brand_name(name: str) -> str:
    value = name.strip().lower()
    value = value.replace("&", " and ")
    value = re.sub(r"[^a-z0-9\s-]", "", value)
    value = re.sub(r"\s+", "-", value)
    value = re.sub(r"-+", "-", value)
    return value.strip("-")


def _brand_response(brand: Brand) -> BrandResponse:
    return BrandResponse(
        id=brand.id,
        name=brand.name,
        slug=brand.slug,
        region=brand.region,
        fit_tendency=brand.fit_tendency,
        origin_country=brand.origin_country,
        size_entry_count=len(brand.size_entries),
    )


def list_brands(db: Session, *, search: str | None = None) -> BrandListResponse:
    stmt = select(Brand).options(joinedload(Brand.size_entries)).order_by(Brand.name.asc())
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Brand.name.ilike(pattern))
    brands = list(db.scalars(stmt).unique().all())
    return BrandListResponse(
        items=[_brand_response(brand) for brand in brands],
        total=len(brands),
    )


def resolve_brand(db: Session, brand_name: str | None) -> Brand | None:
    if not brand_name:
        return None

    slug = slugify_brand_name(brand_name)
    brand = db.scalar(
        select(Brand).options(joinedload(Brand.size_entries)).where(Brand.slug == slug)
    )
    if brand is not None:
        return brand

    return db.scalar(
        select(Brand)
        .options(joinedload(Brand.size_entries))
        .where(func.lower(Brand.name) == brand_name.strip().lower())
    )


def get_brand_by_slug(db: Session, slug: str) -> Brand:
    brand = db.scalar(
        select(Brand).options(joinedload(Brand.size_entries)).where(Brand.slug == slug)
    )
    if brand is None:
        raise BrandNotFoundError()
    return brand


def get_brand_size_chart(
    db: Session,
    *,
    slug: str,
    gender: str,
    category: str,
) -> BrandSizeChartResponse:
    brand = get_brand_by_slug(db, slug)
    gender_key = gender.strip().lower()
    category_key = category.strip().lower()
    entries = [
        entry
        for entry in brand.size_entries
        if entry.gender == gender_key and entry.category == category_key
    ]
    entries.sort(key=lambda item: _size_sort_key(item.size_label))

    return BrandSizeChartResponse(
        brand=_brand_response(brand),
        gender=gender_key,
        category=category_key,
        entries=[BrandSizeEntryResponse.model_validate(entry) for entry in entries],
        fit_note=FIT_NOTES.get(brand.fit_tendency),
    )


def _size_sort_key(size_label: str) -> tuple[int, str]:
    order = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL"]
    normalized = size_label.strip().upper()
    if normalized in order:
        return (order.index(normalized), size_label)
    try:
        return (100 + int(normalized), size_label)
    except ValueError:
        return (200, size_label)


def _measurement_distance(
    value: float,
    minimum: float | None,
    maximum: float | None,
) -> float:
    if minimum is None or maximum is None:
        return 999.0
    if minimum <= value <= maximum:
        return 0.0
    if value < minimum:
        return minimum - value
    return value - maximum


def _entry_fit_score(
    entry: BrandSizeEntry,
    *,
    chest_cm: float | None,
    waist_cm: float | None,
    hip_cm: float | None,
    shoulder_cm: float | None,
    category: str,
) -> float:
    score = 0.0
    checks = 0

    if category in {"tops", "dresses"} and chest_cm is not None:
        score += _measurement_distance(chest_cm, _to_float(entry.chest_cm_min), _to_float(entry.chest_cm_max))
        checks += 1
    if waist_cm is not None and entry.waist_cm_min is not None:
        score += _measurement_distance(waist_cm, _to_float(entry.waist_cm_min), _to_float(entry.waist_cm_max))
        checks += 1
    if category in {"bottoms", "dresses"} and hip_cm is not None and entry.hip_cm_min is not None:
        score += _measurement_distance(hip_cm, _to_float(entry.hip_cm_min), _to_float(entry.hip_cm_max))
        checks += 1
    if category in {"tops", "dresses"} and shoulder_cm is not None:
        s_min = _to_float(getattr(entry, "shoulder_cm_min", None))
        s_max = _to_float(getattr(entry, "shoulder_cm_max", None))
        if s_min is None and entry.chest_cm_min is not None:
            s_min = float(entry.chest_cm_min) * 0.45
        if s_max is None and entry.chest_cm_max is not None:
            s_max = float(entry.chest_cm_max) * 0.45
        if s_min is not None and s_max is not None:
            score += _measurement_distance(shoulder_cm, s_min, s_max)
            checks += 1

    if checks == 0:
        return 999.0
    return score / checks


def _to_float(value: float | None) -> float | None:
    if value is None:
        return None
    return float(value)


def recommend_brand_size(
    brand: Brand,
    *,
    gender: str,
    category: str,
    chest_cm: float | None = None,
    waist_cm: float | None = None,
    hip_cm: float | None = None,
    shoulder_cm: float | None = None,
) -> BrandSizeEntry | None:
    gender_key = gender.strip().lower()
    category_key = category.strip().lower()
    entries = [
        entry
        for entry in brand.size_entries
        if entry.gender in {gender_key, "unisex"} and entry.category == category_key
    ]
    if not entries:
        return None

    ranked = sorted(
        entries,
        key=lambda entry: (
            _entry_fit_score(
                entry,
                chest_cm=chest_cm,
                waist_cm=waist_cm,
                hip_cm=hip_cm,
                shoulder_cm=shoulder_cm,
                category=category_key,
            ),
            _size_sort_key(entry.size_label),
        ),
    )
    return ranked[0]


def create_brand_with_entries(db: Session, payload: BrandCreate) -> Brand:
    slug = payload.slug or slugify_brand_name(payload.name)
    brand = Brand(
        name=payload.name.strip(),
        slug=slug,
        region=payload.region,
        fit_tendency=payload.fit_tendency,
        origin_country=payload.origin_country,
    )
    db.add(brand)
    db.flush()

    for entry in payload.size_entries:
        db.add(
            BrandSizeEntry(
                brand_id=brand.id,
                gender=entry.gender,
                category=entry.category,
                size_label=entry.size_label.strip().upper(),
                chest_cm_min=entry.chest_cm_min,
                chest_cm_max=entry.chest_cm_max,
                waist_cm_min=entry.waist_cm_min,
                waist_cm_max=entry.waist_cm_max,
                hip_cm_min=entry.hip_cm_min,
                hip_cm_max=entry.hip_cm_max,
                inseam_cm_min=entry.inseam_cm_min,
                inseam_cm_max=entry.inseam_cm_max,
            )
        )

    db.commit()
    db.refresh(brand)
    return get_brand_by_slug(db, brand.slug)


def _upsert_brand_seed_items(
    db: Session,
    items: list[dict],
) -> tuple[int, int, int, int]:
    brands_created = 0
    brands_updated = 0
    entries_created = 0
    entries_updated = 0

    for item in items:
        existing = db.scalar(select(Brand).where(Brand.slug == item["slug"]))
        if existing is None:
            brand = Brand(
                name=item["name"],
                slug=item["slug"],
                region=item["region"],
                fit_tendency=item["fit_tendency"],
                origin_country=item.get("origin_country"),
            )
            db.add(brand)
            db.flush()
            brands_created += 1
        else:
            brand = existing
            brand.name = item["name"]
            brand.region = item["region"]
            brand.fit_tendency = item["fit_tendency"]
            brand.origin_country = item.get("origin_country")
            brands_updated += 1

        for entry_data in item["size_entries"]:
            existing_entry = db.scalar(
                select(BrandSizeEntry).where(
                    BrandSizeEntry.brand_id == brand.id,
                    BrandSizeEntry.gender == entry_data["gender"],
                    BrandSizeEntry.category == entry_data["category"],
                    BrandSizeEntry.size_label == entry_data["size_label"],
                )
            )
            if existing_entry is None:
                db.add(BrandSizeEntry(brand_id=brand.id, **entry_data))
                entries_created += 1
            else:
                for field, value in entry_data.items():
                    setattr(existing_entry, field, value)
                entries_updated += 1

    return brands_created, brands_updated, entries_created, entries_updated


def import_brand_size_data(db: Session, items: list[dict]) -> BrandSeedResponse:
    brands_created, brands_updated, entries_created, entries_updated = _upsert_brand_seed_items(
        db, items
    )
    db.commit()

    total_brands = db.scalar(select(func.count()).select_from(Brand)) or 0
    total_entries = db.scalar(select(func.count()).select_from(BrandSizeEntry)) or 0

    return BrandSeedResponse(
        brands_created=brands_created,
        brands_updated=brands_updated,
        entries_created=entries_created,
        entries_updated=entries_updated,
        total_brands=total_brands,
        total_entries=total_entries,
    )


def seed_brand_size_data(db: Session) -> BrandSeedResponse:
    all_items = [*BRAND_SIZE_SEED_DATA, *BRAND_SIZE_ONLINE_DATA]
    brands_created, brands_updated, entries_created, entries_updated = _upsert_brand_seed_items(
        db, all_items
    )
    db.commit()

    total_brands = db.scalar(select(func.count()).select_from(Brand)) or 0
    total_entries = db.scalar(select(func.count()).select_from(BrandSizeEntry)) or 0

    return BrandSeedResponse(
        brands_created=brands_created,
        brands_updated=brands_updated,
        entries_created=entries_created,
        entries_updated=entries_updated,
        total_brands=total_brands,
        total_entries=total_entries,
    )
