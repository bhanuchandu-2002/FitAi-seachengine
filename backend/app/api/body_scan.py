from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.data.body_presets import list_presets
from app.database.session import get_db
from app.models.user import User
from app.schemas.body_scan import (
    BodyMeasurementsResponse,
    BodyPresetCatalogResponse,
    BodyScanResponse,
    BodyScanSummaryResponse,
)
from app.services.body_scan_service import (
    BodyScanError,
    BodyScanResult,
    get_body_scan_summary,
    process_body_scan,
    process_preset_avatar,
)
from app.services.profile_service import ProfileNotFoundError, get_profile

router = APIRouter(prefix="/api/v1/body-scan", tags=["body-scan"])


def _to_response(result: BodyScanResult) -> BodyScanResponse:
    return BodyScanResponse(
        measurements=BodyMeasurementsResponse(
            height_cm=result.measurements.height_cm,
            shoulder_cm=result.measurements.shoulder_cm,
            chest_cm=result.measurements.chest_cm,
            waist_cm=result.measurements.waist_cm,
            hip_cm=result.measurements.hip_cm,
            preferred_size=result.measurements.preferred_size,
            confidence=result.measurements.confidence,
        ),
        front_photo_url=result.front_photo_url,
        back_photo_url=result.back_photo_url,
        statue_url=result.statue_url,
        notes=result.notes,
        left_photo_url=result.left_photo_url,
        right_photo_url=result.right_photo_url,
        side_photo_url=result.side_photo_url,
        photo_urls=result.photo_urls,
    )


@router.get("/presets", response_model=BodyPresetCatalogResponse)
def get_body_presets(
    height_cm: float | None = Query(default=None, ge=120, le=230),
    gender: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BodyPresetCatalogResponse:
    resolved_gender = gender
    resolved_height = height_cm
    try:
        profile = get_profile(db, current_user)
        resolved_gender = gender or profile.gender
        resolved_height = height_cm or (
            float(profile.height_cm) if profile.height_cm else None
        )
    except ProfileNotFoundError:
        pass
    catalog = list_presets(height_cm=resolved_height or 170, gender=resolved_gender)
    return BodyPresetCatalogResponse(**catalog)


@router.post("/from-preset", response_model=BodyScanResponse, status_code=status.HTTP_201_CREATED)
async def create_avatar_from_preset(
    face_photo: UploadFile = File(..., description="Close-up face photo"),
    height_cm: float | None = Form(default=None),
    shape_id: str = Form(...),
    shoulder_id: str = Form(default="regular"),
    preferred_size: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BodyScanResponse:
    try:
        result = process_preset_avatar(
            db,
            current_user,
            face_bytes=await face_photo.read(),
            height_cm=height_cm,
            shape_id=shape_id,
            shoulder_id=shoulder_id,
            preferred_size=preferred_size,
            content_type=face_photo.content_type,
        )
    except BodyScanError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _to_response(result)


@router.post("", response_model=BodyScanResponse, status_code=status.HTTP_201_CREATED)
async def create_body_scan(
    front_photo: UploadFile = File(..., description="Full-body front photo"),
    back_photo: UploadFile = File(..., description="Full-body back photo"),
    left_photo: UploadFile | None = File(default=None, description="Optional left side"),
    right_photo: UploadFile | None = File(default=None, description="Optional right side"),
    side_photo: UploadFile | None = File(default=None, description="Optional profile/side"),
    height_cm: float | None = Form(default=None),
    preferred_size: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BodyScanResponse:
    try:
        photos: dict[str, bytes] = {
            "front": await front_photo.read(),
            "back": await back_photo.read(),
        }
        content_types: dict[str, str | None] = {
            "front": front_photo.content_type,
            "back": back_photo.content_type,
        }

        optional = {
            "left": left_photo,
            "right": right_photo,
            "side": side_photo,
        }
        for slot, upload in optional.items():
            if upload is not None and upload.filename:
                photos[slot] = await upload.read()
                content_types[slot] = upload.content_type

        result = process_body_scan(
            db,
            current_user,
            photos=photos,
            height_cm=height_cm,
            content_types=content_types,
            preferred_size=preferred_size,
        )
    except BodyScanError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return _to_response(result)


@router.get("", response_model=BodyScanSummaryResponse)
def get_body_scan(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BodyScanSummaryResponse:
    try:
        profile = get_profile(db, current_user)
    except ProfileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        ) from None

    summary = get_body_scan_summary(profile)
    if summary is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No avatar yet. Pick a body type and upload your face.",
        )
    return BodyScanSummaryResponse(**summary)
