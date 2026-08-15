from datetime import datetime

from pydantic import BaseModel, Field


class BodyMeasurementsResponse(BaseModel):
    height_cm: float
    shoulder_cm: float
    chest_cm: float
    waist_cm: float
    hip_cm: float
    preferred_size: str
    confidence: float = Field(ge=0, le=100)


class BodyScanResponse(BaseModel):
    measurements: BodyMeasurementsResponse
    front_photo_url: str
    back_photo_url: str
    statue_url: str
    notes: list[str] = Field(default_factory=list)
    left_photo_url: str | None = None
    right_photo_url: str | None = None
    side_photo_url: str | None = None
    photo_urls: dict[str, str] = Field(default_factory=dict)


class BodyPresetMeasurementsResponse(BaseModel):
    shoulder_cm: float
    chest_cm: float
    waist_cm: float
    hip_cm: float
    preferred_size: str


class BodyPresetShapeResponse(BaseModel):
    id: str
    label: str
    hint: str
    measurements: BodyPresetMeasurementsResponse


class BodyPresetShoulderResponse(BaseModel):
    id: str
    label: str
    hint: str
    factor: float


class BodyPresetCatalogResponse(BaseModel):
    gender: str
    height_cm: float
    shapes: list[BodyPresetShapeResponse]
    shoulders: list[BodyPresetShoulderResponse]
    note: str


class BodyScanSummaryResponse(BaseModel):
    height_cm: float | None = None
    shoulder_cm: float | None = None
    chest_cm: float | None = None
    waist_cm: float | None = None
    hip_cm: float | None = None
    preferred_size: str | None = None
    front_photo_url: str | None = None
    back_photo_url: str | None = None
    statue_url: str | None = None
    left_photo_url: str | None = None
    right_photo_url: str | None = None
    side_photo_url: str | None = None
    scanned_at: datetime | None = None
