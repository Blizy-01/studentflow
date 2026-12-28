"""Authentication endpoints: register, login, refresh, logout."""

from fastapi import APIRouter, Depends, status

from app.api.deps import get_auth_service, get_current_user
from app.core.rate_limit import enforce_auth_rate_limit
from app.models.user import User
from app.schemas.user import (
    RefreshTokenRequest,
    TokenPairResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student account",
    dependencies=[Depends(enforce_auth_rate_limit("auth_register"))],
)
async def register(
    payload: UserRegisterRequest,
    service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    """Create a new user account with Argon2id-hashed password."""
    user = await service.register(payload)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenPairResponse,
    summary="Authenticate and obtain access & refresh tokens",
    dependencies=[Depends(enforce_auth_rate_limit("auth_login"))],
)
async def login(
    payload: UserLoginRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse:
    """Verify credentials and issue a JWT access token and revocable refresh token."""
    return await service.login(payload)


@router.post(
    "/refresh",
    response_model=TokenPairResponse,
    summary="Rotate refresh token and issue a new token pair",
    dependencies=[Depends(enforce_auth_rate_limit("auth_refresh"))],
)
async def refresh_tokens(
    payload: RefreshTokenRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse:
    """Exchange a valid refresh token for a new access/refresh pair."""
    return await service.refresh(payload.refresh_token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke refresh token on logout",
)
async def logout(
    payload: RefreshTokenRequest,
    current_user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> None:
    """Invalidate the provided refresh token so it can no longer be used."""
    await service.logout(payload.refresh_token, current_user.id)
