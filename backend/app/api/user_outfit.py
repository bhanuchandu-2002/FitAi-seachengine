from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.user_outfit import UserOutfitResponse, UserOutfitUpdate
from app.services.user_outfit_service import get_user_outfit, save_user_outfit

router = APIRouter(prefix="/api/v1/outfits", tags=["outfits"])


@router.get("/me", response_model=UserOutfitResponse)
def get_my_outfit_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOutfitResponse:
    return get_user_outfit(db, current_user)


@router.put("/me", response_model=UserOutfitResponse)
def save_my_outfit_endpoint(
    payload: UserOutfitUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOutfitResponse:
    return save_user_outfit(db, current_user, payload.items)
