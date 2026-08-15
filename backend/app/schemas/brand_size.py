from uuid import UUID

from pydantic import BaseModel, Field


class BrandResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    region: str
    fit_tendency: str
    origin_country: str | None = None
    size_entry_count: int = 0

    model_config = {"from_attributes": True}


class BrandListResponse(BaseModel):
    items: list[BrandResponse]
    total: int


class BrandSizeEntryResponse(BaseModel):
    id: UUID
    gender: str
    category: str
    size_label: str
    chest_cm_min: float | None = None
    chest_cm_max: float | None = None
    waist_cm_min: float | None = None
    waist_cm_max: float | None = None
    hip_cm_min: float | None = None
    hip_cm_max: float | None = None
    shoulder_cm_min: float | None = None
    shoulder_cm_max: float | None = None
    inseam_cm_min: float | None = None
    inseam_cm_max: float | None = None

    model_config = {"from_attributes": True}


class BrandSizeChartResponse(BaseModel):
    brand: BrandResponse
    gender: str
    category: str
    entries: list[BrandSizeEntryResponse]
    fit_note: str | None = None


class BrandSizeEntryCreate(BaseModel):
    gender: str = Field(pattern="^(men|women|unisex)$")
    category: str = Field(pattern="^(tops|bottoms|dresses|footwear)$")
    size_label: str = Field(min_length=1, max_length=20)
    chest_cm_min: float | None = Field(default=None, ge=0, le=250)
    chest_cm_max: float | None = Field(default=None, ge=0, le=250)
    waist_cm_min: float | None = Field(default=None, ge=0, le=250)
    waist_cm_max: float | None = Field(default=None, ge=0, le=250)
    hip_cm_min: float | None = Field(default=None, ge=0, le=250)
    hip_cm_max: float | None = Field(default=None, ge=0, le=250)
    shoulder_cm_min: float | None = Field(default=None, ge=0, le=100)
    shoulder_cm_max: float | None = Field(default=None, ge=0, le=100)
    inseam_cm_min: float | None = Field(default=None, ge=0, le=250)
    inseam_cm_max: float | None = Field(default=None, ge=0, le=250)


class BrandCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: str | None = Field(default=None, max_length=120)
    region: str = Field(default="GLOBAL", max_length=20)
    fit_tendency: str = Field(
        default="true_to_size",
        pattern="^(runs_small|true_to_size|runs_large)$",
    )
    origin_country: str | None = Field(default=None, max_length=80)
    size_entries: list[BrandSizeEntryCreate] = Field(default_factory=list)


class BrandSeedResponse(BaseModel):
    brands_created: int
    brands_updated: int
    entries_created: int
    entries_updated: int
    total_brands: int
    total_entries: int


class BrandImportRequest(BaseModel):
    brands: list[BrandCreate] = Field(min_length=1)
