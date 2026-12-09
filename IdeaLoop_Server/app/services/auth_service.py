"""Authentication orchestration service for Google & Microsoft OAuth + Account Linking."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AuthenticationError, AuthorizationError, ConflictError
from app.core.security import generate_secure_token, hash_token_sha256
from app.models.oauth_account import OAuthAccount
from app.models.oauth_state import OAuthState
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.admin_service import get_runtime_sso_settings
from app.services.audit_service import AuditService
from app.services.oauth_service import get_oauth_provider
from app.services.token_service import IssuedTokenPair, TokenService
from app.utils.datetime import add_minutes, utc_now
from app.utils.enums import AuditAction, OAuthProvider, Role


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)
        self.token_service = TokenService(session)
        self.audit_service = AuditService(session)

    async def _ensure_sso_provider_enabled(self, provider: OAuthProvider) -> None:
        sso_cfg = await get_runtime_sso_settings(self.session)
        key = f"{provider.value}_enabled"
        if not sso_cfg.get(key, True):
            raise AuthorizationError(
                f"{provider.value.capitalize()} SSO is currently disabled by an administrator."
            )

    async def initiate_oauth_login(
        self,
        *,
        provider: OAuthProvider,
        link_user_id: UUID | None = None,
        redirect_after: str | None = None,
    ) -> str:
        await self._ensure_sso_provider_enabled(provider)
        oauth_provider = get_oauth_provider(provider)
        raw_state = generate_secure_token(32)
        nonce = generate_secure_token(32)

        state_record = OAuthState(
            state_hash=hash_token_sha256(raw_state),
            nonce=nonce,
            provider=provider,
            link_user_id=link_user_id,
            redirect_after=redirect_after,
            expires_at=add_minutes(utc_now(), settings.OAUTH_STATE_EXPIRE_MINUTES),
        )
        await self.user_repo.create_oauth_state(state_record)
        await self.session.commit()

        return oauth_provider.build_authorization_url(state=raw_state, nonce=nonce)

    async def handle_oauth_callback(
        self,
        *,
        provider: OAuthProvider,
        code: str,
        state: str,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> tuple[IssuedTokenPair, str | None]:
        if not code or not state:
            raise AuthenticationError("Missing OAuth authorization code or state")

        await self._ensure_sso_provider_enabled(provider)

        state_hash = hash_token_sha256(state)
        state_record = await self.user_repo.consume_oauth_state(state_hash, provider)
        if state_record is None:
            raise AuthenticationError("Invalid, expired, or already used OAuth state")
        # Persist state consumption immediately so failed provider exchanges cannot replay the state
        await self.session.commit()

        oauth_provider = get_oauth_provider(provider)
        identity = await oauth_provider.exchange_code_and_verify(
            code=code, expected_nonce=state_record.nonce
        )

        # Case 1: Explicit authenticated account linking flow
        if state_record.link_user_id is not None:
            user = await self._link_oauth_account(
                target_user_id=state_record.link_user_id,
                provider=provider,
                provider_subject=identity.provider_subject,
                provider_email=identity.email,
                ip_address=ip_address,
            )
            token_pair = await self.token_service.issue_token_pair(
                user=user, user_agent=user_agent, ip_address=ip_address
            )
            await self.session.commit()
            user = await self.user_repo.get_by_id_with_oauth(user.id) or user
            return (
                IssuedTokenPair(
                    access_token=token_pair.access_token,
                    refresh_token=token_pair.refresh_token,
                    expires_in=token_pair.expires_in,
                    session_id=token_pair.session_id,
                    user=user,
                ),
                state_record.redirect_after,
            )

        # Case 2: Standard OAuth login
        oauth_account = await self.user_repo.get_oauth_account(
            provider, identity.provider_subject
        )

        if oauth_account is not None:
            user = oauth_account.user
            if not user.is_active:
                raise AuthenticationError("Your account has been deactivated")
            user.last_login_at = utc_now()
            if identity.profile_picture and not user.profile_picture:
                user.profile_picture = identity.profile_picture
            if oauth_account.provider_email != identity.email:
                oauth_account.provider_email = identity.email
        else:
            # Never auto-merge accounts across providers solely on matching email.
            # Only allow claiming a pre-provisioned CLI account that has no OAuth links yet.
            existing_email_user = await self.user_repo.get_by_email(identity.email)
            if existing_email_user is not None:
                if (
                    existing_email_user.oauth_accounts
                    or not identity.email_verified
                    or existing_email_user.role != Role.USER
                ):
                    raise ConflictError(
                        "An account with this email already exists via another sign-in provider. "
                        "Sign in with your original provider and link this identity explicitly."
                    )
                if not existing_email_user.is_active:
                    raise AuthenticationError("Your account has been deactivated")
                user = existing_email_user
                user.last_login_at = utc_now()
                if identity.profile_picture and not user.profile_picture:
                    user.profile_picture = identity.profile_picture
                claimed_oauth = OAuthAccount(
                    user_id=user.id,
                    provider=provider,
                    provider_subject=identity.provider_subject,
                    provider_email=identity.email,
                )
                await self.user_repo.add_oauth_account(claimed_oauth)
                await self.audit_service.log(
                    action=AuditAction.OAUTH_ACCOUNT_LINKED,
                    entity_type="oauth_account",
                    entity_id=claimed_oauth.id,
                    actor_id=user.id,
                    after_state={"provider": provider.value, "provider_email": identity.email, "pre_provisioned": True},
                    ip_address=ip_address,
                )
            else:
                user = User(
                    full_name=identity.full_name,
                    email=identity.email,
                    profile_picture=identity.profile_picture,
                    is_active=True,
                    is_verified=identity.email_verified,
                    role=Role.USER,
                    last_login_at=utc_now(),
                )
                await self.user_repo.add(user)

                new_oauth = OAuthAccount(
                    user_id=user.id,
                    provider=provider,
                    provider_subject=identity.provider_subject,
                    provider_email=identity.email,
                )
                await self.user_repo.add_oauth_account(new_oauth)
                await self.audit_service.log(
                    action=AuditAction.USER_CREATED,
                    entity_type="user",
                    entity_id=user.id,
                    actor_id=user.id,
                    after_state={"email": user.email, "role": user.role.value, "provider": provider.value},
                    ip_address=ip_address,
                )

        await self.audit_service.log(
            action=AuditAction.USER_LOGIN,
            entity_type="user",
            entity_id=user.id,
            actor_id=user.id,
            metadata_info={"provider": provider.value},
            ip_address=ip_address,
        )

        token_pair = await self.token_service.issue_token_pair(
            user=user, user_agent=user_agent, ip_address=ip_address
        )
        await self.session.commit()
        user_loaded = await self.user_repo.get_by_id_with_oauth(user.id) or user

        return (
            IssuedTokenPair(
                access_token=token_pair.access_token,
                refresh_token=token_pair.refresh_token,
                expires_in=token_pair.expires_in,
                session_id=token_pair.session_id,
                user=user_loaded,
            ),
            state_record.redirect_after,
        )

    async def _link_oauth_account(
        self,
        *,
        target_user_id: UUID,
        provider: OAuthProvider,
        provider_subject: str,
        provider_email: str,
        ip_address: str | None = None,
    ) -> User:
        user = await self.user_repo.get_by_id_with_oauth(target_user_id)
        if user is None or not user.is_active:
            raise AuthenticationError("Target user account not found or inactive")

        existing = await self.user_repo.get_oauth_account(provider, provider_subject)
        if existing is not None:
            if existing.user_id == user.id:
                return user
            raise ConflictError("This external identity is already linked to another user.")

        # Ensure user doesn't link two different subjects for the same provider
        for linked in user.oauth_accounts:
            if linked.provider == provider:
                raise ConflictError(f"A {provider.value} account is already linked to your profile.")

        account = OAuthAccount(
            user_id=user.id,
            provider=provider,
            provider_subject=provider_subject,
            provider_email=provider_email,
        )
        await self.user_repo.add_oauth_account(account)
        await self.audit_service.log(
            action=AuditAction.OAUTH_ACCOUNT_LINKED,
            entity_type="oauth_account",
            entity_id=account.id,
            actor_id=user.id,
            after_state={"provider": provider.value, "provider_email": provider_email},
            ip_address=ip_address,
        )
        return user
