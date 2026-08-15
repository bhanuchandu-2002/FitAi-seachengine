from fastapi import APIRouter

from app.schemas.outfit import (
    OutfitRecommendationRequest,
    OutfitRecommendationResponse,
)
from app.services.outfit.outfit_service import generate_outfit_recommendation
from app.services.product_search.factory import get_product_search_provider

router = APIRouter(
    prefix="/api/v1/outfit-recommendation",
    tags=["outfit-recommendation"],
)


@router.post("", response_model=OutfitRecommendationResponse)
def create_outfit_recommendation(
    request: OutfitRecommendationRequest,
) -> OutfitRecommendationResponse:
    return generate_outfit_recommendation(
        items=request.items,
        occasion=request.occasion,
        product_search_provider=get_product_search_provider(),
    )
