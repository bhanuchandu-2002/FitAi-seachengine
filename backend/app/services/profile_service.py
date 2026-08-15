from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_profile import UserProfile
from app.schemas.profile import ProfileCreate, ProfileUpdate


class ProfileAlreadyExistsError(Exception):
    pass


class ProfileNotFoundError(Exception):
    pass


def create_profile(
    db: Session,
    user: User,
    profile_data: ProfileCreate,
) -> UserProfile:
    existing_profile = db.scalar(
        select(UserProfile).where(UserProfile.user_id == user.id)
    )
    if existing_profile is not None:
        raise ProfileAlreadyExistsError()

    profile = UserProfile(
        user_id=user.id,
        **profile_data.model_dump(exclude_none=True),
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def get_profile(db: Session, user: User) -> UserProfile:
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if profile is None:
        raise ProfileNotFoundError()
    return profile


def update_profile(
    db: Session,
    user: User,
    profile_data: ProfileUpdate,
) -> UserProfile:
    profile = get_profile(db, user)
    update_data = profile_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return profile


def delete_profile(db: Session, user: User) -> None:
    profile = get_profile(db, user)
    db.delete(profile)
    db.commit()
