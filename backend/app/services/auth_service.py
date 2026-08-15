from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_email_verification_token,
    create_password_reset_token,
    decode_email_verification_token,
    decode_password_reset_token,
    hash_password,
    verify_password,
)
from jwt import InvalidTokenError
from app.models.user import User
from app.schemas.auth import TokenResponse
from app.schemas.user import UserCreate
from app.services import email_service


class DuplicateEmailError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InvalidResetTokenError(Exception):
    pass


class InvalidVerificationTokenError(Exception):
    pass


class UserNotFoundError(Exception):
    pass


class AlreadyVerifiedError(Exception):
    pass


def register_user(db: Session, user_data: UserCreate) -> tuple[User, str | None]:
    existing_user = db.scalar(select(User).where(User.email == user_data.email))
    if existing_user is not None:
        raise DuplicateEmailError()

    auto_verify = not email_service.is_email_configured()
    user = User(
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        full_name=user_data.full_name,
        is_admin=(
            settings.ADMIN_EMAIL.strip().lower() == user_data.email.strip().lower()
            if settings.ADMIN_EMAIL
            else False
        ),
        is_verified=auto_verify,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    verification_token: str | None = None
    if not auto_verify:
        token = create_email_verification_token(user.id)
        if email_service.is_email_configured():
            email_service.send_verification_email(user.email, token)
        elif settings.DEBUG:
            verification_token = token

    return user, verification_token


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError()
    return user


def create_token_for_user(user: User) -> TokenResponse:
    access_token = create_access_token(subject=user.id)
    return TokenResponse(access_token=access_token, token_type="bearer")


def request_password_reset(db: Session, email: str) -> str | None:
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        return None

    token = create_password_reset_token(user.id)
    if email_service.is_email_configured():
        email_service.send_password_reset_email(user.email, token)
        return None
    if settings.DEBUG:
        return token
    return None


def reset_password(db: Session, token: str, new_password: str) -> User:
    try:
        user_id = decode_password_reset_token(token)
    except (InvalidTokenError, ValueError) as exc:
        raise InvalidResetTokenError() from exc

    user = db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise UserNotFoundError()

    user.password_hash = hash_password(new_password)
    db.commit()
    db.refresh(user)
    return user


def verify_email(db: Session, token: str) -> User:
    try:
        user_id = decode_email_verification_token(token)
    except (InvalidTokenError, ValueError) as exc:
        raise InvalidVerificationTokenError() from exc

    user = db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise UserNotFoundError()
    if user.is_verified:
        raise AlreadyVerifiedError()

    user.is_verified = True
    db.commit()
    db.refresh(user)
    return user


def resend_verification_email(db: Session, user: User) -> str | None:
    if user.is_verified:
        raise AlreadyVerifiedError()

    token = create_email_verification_token(user.id)
    if email_service.is_email_configured():
        email_service.send_verification_email(user.email, token)
        return None
    if settings.DEBUG:
        return token
    return None
