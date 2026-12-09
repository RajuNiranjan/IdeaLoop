"""Custom JWT access token and atomic rotating refresh token service."""

from dataclasses import dataclass
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AuthenticationError
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_secure_token,
    hash_token_sha256,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.audit_service import AuditService
from app.utils.datetime import add_days, ensure_utc, utc_now
from app.utils.enums import AuditAction


@dataclass(frozen=True)
class IssuedTokenPair:
    access_token: str
    refresh_token: str
    expires_in: int
    session_id: UUID
    user: User


class TokenService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)
        self.audit_service = AuditService(session)

    async def issue_token_pair(
        self,
        *,
        user: User,
        user_agent: str | None = None,
        ip_address: str | None = None,
        session_id: UUID | None = None,
        family_id: UUID | None = None,
    ) -> IssuedTokenPair:
        if not user.is_active:
            raise AuthenticationError("User account is deactivated")

        sid = session_id or uuid4()
        fid = family_id or uuid4()
        raw_refresh = generate_secure_token(48)
        token_hash = hash_token_sha256(raw_refresh)
        expires_at = add_days(utc_now(), settings.REFRESH_TOKEN_EXPIRE_DAYS)

        refresh_record = RefreshToken(
            user_id=user.id,
            token_hash=token_hash,
            session_id=sid,
            family_id=fid,
            expires_at=expires_at,
            user_agent=user_agent[:500] if user_agent else None,
            ip_address=ip_address,
        )
        await self.user_repo.create_refresh_token(refresh_record)

        access_token, _claims = create_access_token(
            user_id=user.id,
            session_id=sid,
            role=user.role.value,
        )
        return IssuedTokenPair(
            access_token=access_token,
            refresh_token=raw_refresh,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            session_id=sid,
            user=user,
        )

    def verify_access_token(self, token: str) -> dict:
        return decode_access_token(token)

    async def rotate_refresh_token(
        self,
        *,
        raw_refresh_token: str,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> IssuedTokenPair:
        """Atomically rotate a refresh token with reuse detection and row-level locking."""
        if not raw_refresh_token or not raw_refresh_token.strip():
            raise AuthenticationError("Refresh token is required")

        token_hash = hash_token_sha256(raw_refresh_token)
        existing = await self.user_repo.get_refresh_token_for_update(token_hash)
        if existing is None:
            raise AuthenticationError("Invalid refresh token")

        now = utc_now()

        if ensure_utc(existing.expires_at) <= now:
            if existing.revoked_at is None:
                existing.revoked_at = now
                await self.session.commit()
            raise AuthenticationError("Refresh token has expired")

        # Reuse detection: token was already revoked or rotated before expiry
        if existing.revoked_at is not None:
            await self.user_repo.revoke_token_family(existing.family_id)
            await self.audit_service.log(
                action=AuditAction.TOKEN_REUSE_DETECTED,
                entity_type="refresh_token",
                entity_id=existing.id,
                actor_id=existing.user_id,
                metadata_info={
                    "session_id": str(existing.session_id),
                    "family_id": str(existing.family_id),
                },
                ip_address=ip_address,
            )
            await self.session.commit()
            raise AuthenticationError(
                "Refresh token reuse detected. All tokens in this session family have been revoked."
            )

        if ensure_utc(existing.expires_at) <= now:
            existing.revoked_at = now
            await self.session.commit()
            raise AuthenticationError("Refresh token has expired")

        user = await self.user_repo.get_by_id_with_oauth(existing.user_id)
        if user is None or not user.is_active:
            await self.user_repo.revoke_token_family(existing.family_id)
            await self.session.commit()
            raise AuthenticationError("User account is inactive or unavailable")

        # Create replacement refresh token in the same session & family
        new_raw_refresh = generate_secure_token(48)
        new_hash = hash_token_sha256(new_raw_refresh)
        new_expires = add_days(now, settings.REFRESH_TOKEN_EXPIRE_DAYS)

        new_record = RefreshToken(
            user_id=user.id,
            token_hash=new_hash,
            session_id=existing.session_id,
            family_id=existing.family_id,
            expires_at=new_expires,
            user_agent=user_agent[:500] if user_agent else existing.user_agent,
            ip_address=ip_address or existing.ip_address,
        )
        await self.user_repo.create_refresh_token(new_record)

        existing.revoked_at = now
        existing.last_used_at = now
        existing.replaced_by_token_id = new_record.id

        access_token, _claims = create_access_token(
            user_id=user.id,
            session_id=existing.session_id,
            role=user.role.value,
        )
        await self.session.commit()

        return IssuedTokenPair(
            access_token=access_token,
            refresh_token=new_raw_refresh,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            session_id=existing.session_id,
            user=user,
        )

    async def revoke_refresh_token(
        self,
        *,
        raw_refresh_token: str,
        actor_id: UUID | None = None,
        ip_address: str | None = None,
    ) -> None:
        token_hash = hash_token_sha256(raw_refresh_token)
        existing = await self.user_repo.get_refresh_token_for_update(token_hash)
        if existing is None:
            return
        await self.user_repo.revoke_token_family(existing.family_id)
        await self.audit_service.log(
            action=AuditAction.USER_LOGOUT,
            entity_type="session",
            entity_id=existing.session_id,
            actor_id=actor_id or existing.user_id,
            ip_address=ip_address,
        )
        await self.session.commit()

    async def revoke_all_user_sessions(
        self, *, user_id: UUID, ip_address: str | None = None
    ) -> int:
        revoked_count = await self.user_repo.revoke_user_sessions(user_id)
        await self.audit_service.log(
            action=AuditAction.USER_LOGOUT_ALL,
            entity_type="user",
            entity_id=user_id,
            actor_id=user_id,
            metadata_info={"revoked_tokens": revoked_count},
            ip_address=ip_address,
        )
        await self.session.commit()
        return revoked_count
