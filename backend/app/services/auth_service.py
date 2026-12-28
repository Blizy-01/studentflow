"""Authentication and user profile business logic."""

import uuid
from datetime import UTC, datetime

from app.core.config import get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.user import (
    PasswordChangeRequest,
    TokenPairResponse,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
)


class AuthService:
    """Handles user registration, authentication, token rotation, and profile updates."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo
        self.settings = get_settings()

    async def register(self, payload: UserRegisterRequest) -> User:
        existing = await self.user_repo.get_by_email(payload.email)
        if existing is not None:
            raise ConflictError("An account with this email already exists.")

        return await self.user_repo.create(
            email=payload.email,
            hashed_password=hash_password(payload.password),
            full_name=payload.full_name.strip(),
            timezone=payload.timezone,
        )

    async def login(self, payload: UserLoginRequest) -> TokenPairResponse:
        user = await self.user_repo.get_by_email(payload.email)
        if (
            user is None
            or not user.is_active
            or not verify_password(payload.password, user.hashed_password)
        ):
            raise UnauthorizedError("Invalid email or password.")

        return await self._issue_token_pair(user)

    async def refresh(self, refresh_token: str) -> TokenPairResponse:
        payload = decode_token(refresh_token, expected_type="refresh")
        token_hash = hash_token(refresh_token)
        stored = await self.user_repo.get_refresh_token_by_hash(token_hash)

        now = datetime.now(UTC)
        if stored is None:
            raise UnauthorizedError("Refresh token has been revoked or does not exist.")
        if stored.revoked_at is not None:
            # Reuse of an already-revoked refresh token indicates potential replay/theft:
            # revoke all active refresh tokens for this user.
            await self.user_repo.revoke_all_user_refresh_tokens(stored.user_id, now)
            raise UnauthorizedError("Refresh token has been revoked or does not exist.")

        expires_at = stored.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= now:
            raise UnauthorizedError("Refresh token has expired.")

        user = await self.user_repo.get_by_id(uuid.UUID(payload["sub"]))
        if user is None or not user.is_active:
            raise UnauthorizedError("User account is unavailable.")

        # Rotate: revoke the used refresh token and issue a fresh pair
        await self.user_repo.revoke_refresh_token(stored, now)
        return await self._issue_token_pair(user)

    async def logout(self, refresh_token: str, user_id: uuid.UUID) -> None:
        token_hash = hash_token(refresh_token)
        stored = await self.user_repo.get_refresh_token_by_hash(token_hash)
        if stored is not None and stored.user_id == user_id and stored.revoked_at is None:
            await self.user_repo.revoke_refresh_token(stored, datetime.now(UTC))

    async def update_profile(self, user: User, payload: UserProfileUpdateRequest) -> User:
        full_name = payload.full_name.strip() if payload.full_name is not None else None
        return await self.user_repo.update_profile(
            user, full_name=full_name, timezone=payload.timezone
        )

    async def change_password(self, user: User, payload: PasswordChangeRequest) -> None:
        if not verify_password(payload.current_password, user.hashed_password):
            raise UnauthorizedError("Current password is incorrect.")
        await self.user_repo.update_password(
            user, hashed_password=hash_password(payload.new_password)
        )
        # Revoke all active refresh tokens on password change
        await self.user_repo.revoke_all_user_refresh_tokens(user.id, datetime.now(UTC))

    async def _issue_token_pair(self, user: User) -> TokenPairResponse:
        jti = str(uuid.uuid4())
        access_token = create_access_token(str(user.id))
        refresh_token, expires_at = create_refresh_token(str(user.id), jti=jti)
        await self.user_repo.create_refresh_token(
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            expires_at=expires_at,
        )
        return TokenPairResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=self.settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
