from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    ResendVerificationResponse,
    ResetPasswordRequest,
    TokenResponse,
    VerifyEmailRequest,
    VerifyEmailResponse,
)
from app.schemas.user import RegisterResponse, UserCreate, UserResponse
from app.services.auth_service import (
    AlreadyVerifiedError,
    DuplicateEmailError,
    InvalidCredentialsError,
    InvalidResetTokenError,
    InvalidVerificationTokenError,
    UserNotFoundError,
    authenticate_user,
    create_token_for_user,
    register_user,
    request_password_reset,
    resend_verification_email,
    reset_password,
    verify_email,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(user_data: UserCreate, db: Session = Depends(get_db)) -> RegisterResponse:
    try:
        user, verification_token = register_user(db, user_data)
        return RegisterResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            is_admin=user.is_admin,
            is_verified=user.is_verified,
            created_at=user.created_at,
            updated_at=user.updated_at,
            verification_token=verification_token,
        )
    except DuplicateEmailError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        ) from None


@router.post("/login", response_model=TokenResponse)
def login(login_data: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    try:
        user = authenticate_user(db, login_data.email, login_data.password)
        return create_token_for_user(user)
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password_endpoint(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
) -> ForgotPasswordResponse:
    reset_token = request_password_reset(db, payload.email)
    response = ForgotPasswordResponse(
        message="If an account exists for this email, password reset instructions have been sent.",
    )
    if reset_token is not None:
        response.reset_token = reset_token
    return response


@router.post("/reset-password", response_model=TokenResponse)
def reset_password_endpoint(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    try:
        user = reset_password(db, payload.token, payload.new_password)
        return create_token_for_user(user)
    except InvalidResetTokenError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        ) from None
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        ) from None


@router.post("/verify-email", response_model=VerifyEmailResponse)
def verify_email_endpoint(
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db),
) -> VerifyEmailResponse:
    try:
        user = verify_email(db, payload.token)
        token_response = create_token_for_user(user)
        return VerifyEmailResponse(
            message="Email verified successfully.",
            access_token=token_response.access_token,
        )
    except InvalidVerificationTokenError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token",
        ) from None
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        ) from None
    except AlreadyVerifiedError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already verified",
        ) from None


@router.post("/resend-verification", response_model=ResendVerificationResponse)
def resend_verification_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResendVerificationResponse:
    try:
        verification_token = resend_verification_email(db, current_user)
        response = ResendVerificationResponse(
            message="If your account is unverified, a verification email has been sent.",
        )
        if verification_token is not None:
            response.verification_token = verification_token
        return response
    except AlreadyVerifiedError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already verified",
        ) from None
