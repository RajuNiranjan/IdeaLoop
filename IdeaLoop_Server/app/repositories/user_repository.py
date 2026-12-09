"""User, OAuth account, and refresh token repository."""

from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.oauth_account import OAuthAccount
from app.models.oauth_state import OAuthState
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.base import BaseRepository
from app.utils.datetime import ensure_utc, utc_now
from app.utils.enums import OAuthProvider, Role


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(User, session)

    async def get_by_id_with_oauth(self, user_id: UUID) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.oauth_accounts))
            .where(User.id == user_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.oauth_accounts))
            .where(func.lower(User.email) == email.lower())
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_users(
        self,
        *,
        offset: int,
        limit: int,
        role: Role | None = None,
        is_active: bool | None = None,
        search: str | None = None,
    ) -> tuple[list[User], int]:
        stmt = select(User)
        count_stmt = select(func.count()).select_from(User)

        filters = []
        if role is not None:
            filters.append(User.role == role)
        if is_active is not None:
            filters.append(User.is_active == is_active)
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(User.full_name.ilike(pattern), User.email.ilike(pattern)))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total_res = await self.session.execute(count_stmt)
        total = int(total_res.scalar_one())

        stmt = stmt.order_by(User.created_at.desc()).offset(offset).limit(limit)
        res = await self.session.execute(stmt)
        return list(res.scalars().all()), total

    async def get_oauth_account(
        self, provider: OAuthProvider, provider_subject: str
    ) -> OAuthAccount | None:
        stmt = (
            select(OAuthAccount)
            .options(selectinload(OAuthAccount.user).selectinload(User.oauth_accounts))
            .where(
                OAuthAccount.provider == provider,
                OAuthAccount.provider_subject == provider_subject,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def add_oauth_account(self, oauth_account: OAuthAccount) -> OAuthAccount:
        self.session.add(oauth_account)
        await self.session.flush()
        await self.session.refresh(oauth_account)
        return oauth_account

    async def create_oauth_state(self, state_record: OAuthState) -> OAuthState:
        self.session.add(state_record)
        await self.session.flush()
        return state_record

    async def consume_oauth_state(
        self, state_hash: str, provider: OAuthProvider
    ) -> OAuthState | None:
        """Atomically lock, validate, and mark an OAuth state as consumed."""
        stmt = (
            select(OAuthState)
            .where(
                OAuthState.state_hash == state_hash,
                OAuthState.provider == provider,
            )
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        record = result.scalar_one_or_none()
        if record is None:
            return None
        now = utc_now()
        if record.consumed_at is not None or ensure_utc(record.expires_at) <= now:
            return None
        record.consumed_at = now
        await self.session.flush()
        return record

    async def create_refresh_token(self, token: RefreshToken) -> RefreshToken:
        self.session.add(token)
        await self.session.flush()
        return token

    async def get_refresh_token_for_update(self, token_hash: str) -> RefreshToken | None:
        stmt = (
            select(RefreshToken)
            .where(RefreshToken.token_hash == token_hash)
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def revoke_token_family(self, family_id: UUID) -> int:
        now = utc_now()
        stmt = (
            update(RefreshToken)
            .where(
                RefreshToken.family_id == family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        res = await self.session.execute(stmt)
        return int(res.rowcount or 0)

    async def revoke_user_sessions(self, user_id: UUID) -> int:
        now = utc_now()
        stmt = (
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        res = await self.session.execute(stmt)
        return int(res.rowcount or 0)

    async def count_active_sessions(self, user_id: UUID) -> int:
        now = utc_now()
        stmt = (
            select(func.count(func.distinct(RefreshToken.session_id)))
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > now,
            )
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())
