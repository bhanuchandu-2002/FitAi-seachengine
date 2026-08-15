from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.product_interaction import InteractionType, ProductInteraction
from app.models.user import User
from app.schemas.interaction import (
    ProductInteractionCreate,
    ProductInteractionListResponse,
    ProductInteractionResponse,
)
from app.schemas.product import ProductResponse
from app.services.interaction_service import (
    get_recently_viewed_products,
    get_user_interactions,
    record_interaction,
)
from app.services.product_service import ProductNotFoundError

router = APIRouter(prefix="/api/v1/interactions", tags=["interactions"])


@router.post(
    "",
    response_model=ProductInteractionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_interaction_endpoint(
    interaction_data: ProductInteractionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductInteraction:
    try:
        return record_interaction(
            db,
            current_user,
            interaction_data.product_id,
            InteractionType(interaction_data.interaction_type),
        )
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid interaction type",
        ) from None


@router.get("", response_model=ProductInteractionListResponse)
def list_interactions_endpoint(
    interaction_type: InteractionType | None = None,
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductInteractionListResponse:
    interactions = get_user_interactions(
        db,
        current_user,
        interaction_type=interaction_type,
        limit=limit,
    )
    return ProductInteractionListResponse(items=interactions)


@router.get("/recently-viewed", response_model=list[ProductResponse])
def recently_viewed_endpoint(
    limit: int = Query(8, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProductResponse]:
    return get_recently_viewed_products(db, current_user, limit=limit)
