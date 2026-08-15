from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_optional_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.size_recommendation import (
    SizeEstimateRequest,
    SizeRecommendationResponse,
)
from app.services.product_service import ProductNotFoundError
from app.services.size_recommendation_service import (
    ProfileRequiredError,
    estimate_size_from_attributes,
    recommend_size,
    recommend_size_preview,
)

router = APIRouter(prefix="/api/v1/size-recommendation", tags=["size-recommendation"])


@router.post("/estimate", response_model=SizeRecommendationResponse)
def size_estimate_endpoint(
    payload: SizeEstimateRequest,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> SizeRecommendationResponse:
    return estimate_size_from_attributes(
        db,
        brand=payload.brand,
        category=payload.category,
        subcategory=payload.subcategory,
        gender=payload.gender,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        body_type=payload.body_type,
        user=current_user,
    )


@router.get("/{product_id}/preview", response_model=SizeRecommendationResponse)
def size_recommendation_preview_endpoint(
    product_id: UUID,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> SizeRecommendationResponse:
    try:
        return recommend_size_preview(db, product_id, current_user)
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None


@router.get("/{product_id}", response_model=SizeRecommendationResponse)
def size_recommendation_endpoint(
    product_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SizeRecommendationResponse:
    try:
        return recommend_size(db, current_user, product_id)
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None
    except ProfileRequiredError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete your profile with height before requesting size recommendations.",
        ) from None
