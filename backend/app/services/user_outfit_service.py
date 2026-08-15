from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_outfit import UserOutfit
from app.schemas.user_outfit import SavedOutfitItem, UserOutfitResponse


def get_user_outfit(db: Session, user: User) -> UserOutfitResponse:
    outfit = db.scalar(select(UserOutfit).where(UserOutfit.user_id == user.id))
    if outfit is None:
        return UserOutfitResponse(items=[], updated_at=None)

    items = [SavedOutfitItem.model_validate(item) for item in outfit.items]
    return UserOutfitResponse(items=items, updated_at=outfit.updated_at)


def save_user_outfit(
    db: Session,
    user: User,
    items: list[SavedOutfitItem],
) -> UserOutfitResponse:
    outfit = db.scalar(select(UserOutfit).where(UserOutfit.user_id == user.id))
    payload = [item.model_dump() for item in items]

    if outfit is None:
        outfit = UserOutfit(user_id=user.id, items=payload)
        db.add(outfit)
    else:
        outfit.items = payload

    db.commit()
    db.refresh(outfit)
    return UserOutfitResponse(
        items=[SavedOutfitItem.model_validate(item) for item in outfit.items],
        updated_at=outfit.updated_at,
    )
