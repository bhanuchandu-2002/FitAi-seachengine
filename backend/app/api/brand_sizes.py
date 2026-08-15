from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_admin_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.brand_size import (
    BrandCreate,
    BrandImportRequest,
    BrandListResponse,
    BrandResponse,
    BrandSeedResponse,
    BrandSizeChartResponse,
)
from app.services.brand_size_service import (
    BrandNotFoundError,
    create_brand_with_entries,
    get_brand_size_chart,
    import_brand_size_data,
    list_brands,
    seed_brand_size_data,
    slugify_brand_name,
)

router = APIRouter(prefix="/api/v1/brands", tags=["brands"])


@router.get("", response_model=BrandListResponse)
def list_brands_endpoint(
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> BrandListResponse:
    return list_brands(db, search=search)


@router.get("/{slug}/size-chart", response_model=BrandSizeChartResponse)
def brand_size_chart_endpoint(
    slug: str,
    gender: str = Query(..., pattern="^(men|women|unisex)$"),
    category: str = Query(..., pattern="^(tops|bottoms|dresses|footwear)$"),
    db: Session = Depends(get_db),
) -> BrandSizeChartResponse:
    try:
        return get_brand_size_chart(db, slug=slug, gender=gender, category=category)
    except BrandNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Brand not found") from None


admin_router = APIRouter(prefix="/api/v1/admin/brand-sizes", tags=["admin-brand-sizes"])


@admin_router.post("", response_model=BrandResponse, status_code=status.HTTP_201_CREATED)
def admin_create_brand_endpoint(
    payload: BrandCreate,
    _: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
) -> BrandResponse:
    brand = create_brand_with_entries(db, payload)
    return BrandResponse(
        id=brand.id,
        name=brand.name,
        slug=brand.slug,
        region=brand.region,
        fit_tendency=brand.fit_tendency,
        origin_country=brand.origin_country,
        size_entry_count=len(brand.size_entries),
    )


@admin_router.post("/seed", response_model=BrandSeedResponse)
def admin_seed_brand_sizes_endpoint(
    _: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
) -> BrandSeedResponse:
    return seed_brand_size_data(db)


@admin_router.post("/import", response_model=BrandSeedResponse)
def admin_import_brand_sizes_endpoint(
    payload: BrandImportRequest,
    _: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
) -> BrandSeedResponse:
    items = []
    for brand in payload.brands:
        slug = brand.slug or slugify_brand_name(brand.name)
        items.append(
            {
                "name": brand.name,
                "slug": slug,
                "region": brand.region,
                "fit_tendency": brand.fit_tendency,
                "origin_country": brand.origin_country,
                "size_entries": [entry.model_dump() for entry in brand.size_entries],
            }
        )
    return import_brand_size_data(db, items)
