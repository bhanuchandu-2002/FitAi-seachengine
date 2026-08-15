from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.recommendation import RecommendationListResponse
from app.services.recommendation.recommendation_service import (
    ProfileRequiredError,
    get_recommendations,
)

router = APIRouter(prefix="/api/v1/recommendations", tags=["recommendations"])


@router.get("", response_model=RecommendationListResponse)
def get_recommendations_endpoint(
    category: str | None = None,
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationListResponse:
    try:
        items = get_recommendations(
            db,
            current_user,
            category=category,
            limit=limit,
        )
    except ProfileRequiredError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user profile is required for personalized recommendations",
        ) from None

    return RecommendationListResponse(items=items)
