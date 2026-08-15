from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

ALGORITHM = "HS256"

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def create_access_token(subject: UUID, expires_delta: timedelta | None = None) -> str:
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    expire = datetime.now(UTC) + expires_delta
    payload = {
        "sub": str(subject),
        "exp": expire,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def create_password_reset_token(subject: UUID) -> str:
    expire = datetime.now(UTC) + timedelta(hours=1)
    payload = {
        "sub": str(subject),
        "purpose": "password_reset",
        "exp": expire,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])


def decode_password_reset_token(token: str) -> UUID:
    payload = decode_access_token(token)
    if payload.get("purpose") != "password_reset":
        raise jwt.InvalidTokenError("Invalid password reset token")
    return UUID(payload["sub"])


def create_email_verification_token(subject: UUID) -> str:
    expire = datetime.now(UTC) + timedelta(hours=24)
    payload = {
        "sub": str(subject),
        "purpose": "email_verify",
        "exp": expire,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_email_verification_token(token: str) -> UUID:
    payload = decode_access_token(token)
    if payload.get("purpose") != "email_verify":
        raise jwt.InvalidTokenError("Invalid email verification token")
    return UUID(payload["sub"])
