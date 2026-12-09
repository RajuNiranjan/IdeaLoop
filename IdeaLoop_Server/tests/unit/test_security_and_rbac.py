"""Unit tests for JWT tokens, refresh token rotation, reuse detection, RBAC, and OAuth state."""

from uuid import uuid4

import pytest

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.permissions import Permission, has_permission
from app.core.security import create_access_token, decode_access_token
from app.services.auth_service import AuthService
from app.services.oauth_service import VerifiedOAuthIdentity
from app.services.token_service import TokenService
from app.utils.enums import OAuthProvider, Role
from tests.conftest import create_test_user


def test_rbac_permissions_hierarchy():
    assert has_permission(Role.USER, Permission.IDEA_CREATE)
    assert not has_permission(Role.USER, Permission.WORKFLOW_DECIDE)
    assert not has_permission(Role.USER, Permission.USER_ROLE_ASSIGN_ADMIN)

    assert has_permission(Role.ADMIN, Permission.WORKFLOW_DECIDE)
    assert has_permission(Role.ADMIN, Permission.AUDIT_VIEW)
    assert not has_permission(Role.ADMIN, Permission.USER_ROLE_ASSIGN_SUPERADMIN)

    assert has_permission(Role.SUPERADMIN, Permission.USER_ROLE_ASSIGN_SUPERADMIN)
    assert has_permission(Role.SUPERADMIN, Permission.AI_CONFIG_MANAGE)


def test_jwt_access_token_creation_and_expiration():
    uid = uuid4()
    sid = uuid4()
    token, claims = create_access_token(user_id=uid, session_id=sid, role=Role.USER.value)
    decoded = decode_access_token(token)
    assert decoded["sub"] == str(uid)
    assert decoded["sid"] == str(sid)
    assert decoded["token_type"] == "access"
    assert decoded["jti"] == claims["jti"]

    expired_token, _ = create_access_token(
        user_id=uid, session_id=sid, role=Role.USER.value, expires_minutes=-5
    )
    with pytest.raises(AuthenticationError, match="expired"):
        decode_access_token(expired_token)


@pytest.mark.asyncio
async def test_refresh_token_rotation_and_reuse_detection(db_session, regular_user):
    token_service = TokenService(db_session)
    pair1 = await token_service.issue_token_pair(user=regular_user)
    await db_session.commit()

    # Rotate once -> succeeds and invalidates pair1.refresh_token
    pair2 = await token_service.rotate_refresh_token(raw_refresh_token=pair1.refresh_token)
    assert pair2.refresh_token != pair1.refresh_token
    assert pair2.session_id == pair1.session_id

    # Reusing pair1.refresh_token triggers reuse detection and revokes the entire family
    with pytest.raises(AuthenticationError, match="reuse detected"):
        await token_service.rotate_refresh_token(raw_refresh_token=pair1.refresh_token)

    # Consequently pair2.refresh_token is now also revoked!
    with pytest.raises(AuthenticationError):
        await token_service.rotate_refresh_token(raw_refresh_token=pair2.refresh_token)


@pytest.mark.asyncio
async def test_logout_and_inactive_user_rejection(db_session):
    inactive = await create_test_user(
        db_session,
        email="inactive@example.com",
        full_name="Inactive User",
        is_active=False,
    )
    token_service = TokenService(db_session)
    with pytest.raises(AuthenticationError, match="deactivated"):
        await token_service.issue_token_pair(user=inactive)

    active = await create_test_user(
        db_session,
        email="active@example.com",
        full_name="Active User",
        is_active=True,
    )
    pair = await token_service.issue_token_pair(user=active)
    await db_session.commit()

    await token_service.revoke_refresh_token(raw_refresh_token=pair.refresh_token)
    with pytest.raises(AuthenticationError):
        await token_service.rotate_refresh_token(raw_refresh_token=pair.refresh_token)


@pytest.mark.asyncio
async def test_oauth_state_validation_and_no_auto_email_merge(db_session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "google-client-id")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "google-secret")
    monkeypatch.setattr(settings, "MICROSOFT_CLIENT_ID", "ms-client-id")
    monkeypatch.setattr(settings, "MICROSOFT_CLIENT_SECRET", "ms-secret")

    auth_service = AuthService(db_session)
    auth_url = await auth_service.initiate_oauth_login(provider=OAuthProvider.GOOGLE)
    assert "accounts.google.com" in auth_url

    # Extract state from query string
    from urllib.parse import parse_qs, urlparse

    state = parse_qs(urlparse(auth_url).query)["state"][0]

    # Mock Google code exchange & verification
    class FakeGoogleProvider:
        def build_authorization_url(self, *, state: str, nonce: str) -> str:
            return f"https://accounts.google.com/o/oauth2/v2/auth?state={state}&nonce={nonce}"

        async def exchange_code_and_verify(self, *, code: str, expected_nonce: str) -> VerifiedOAuthIdentity:
            assert code == "auth-code-123"
            assert expected_nonce
            return VerifiedOAuthIdentity(
                provider=OAuthProvider.GOOGLE,
                provider_subject="google-sub-1",
                email="shared@example.com",
                email_verified=True,
                full_name="Shared Email User",
                profile_picture=None,
            )

    monkeypatch.setattr(
        "app.services.auth_service.get_oauth_provider",
        lambda _p: FakeGoogleProvider(),
    )

    pair, _ = await auth_service.handle_oauth_callback(
        provider=OAuthProvider.GOOGLE, code="auth-code-123", state=state
    )
    assert pair.user.role == Role.USER
    assert pair.user.email == "shared@example.com"

    # Replaying the same state must fail
    with pytest.raises(AuthenticationError, match="Invalid, expired, or already used"):
        await auth_service.handle_oauth_callback(
            provider=OAuthProvider.GOOGLE, code="auth-code-123", state=state
        )

    # Logging in via Microsoft with the same email must NOT auto-merge
    class FakeMicrosoftProvider:
        def build_authorization_url(self, *, state: str, nonce: str) -> str:
            return f"https://login.microsoftonline.com/common/oauth2/v2.0/authorize?state={state}&nonce={nonce}"

        async def exchange_code_and_verify(self, *, code: str, expected_nonce: str) -> VerifiedOAuthIdentity:
            return VerifiedOAuthIdentity(
                provider=OAuthProvider.MICROSOFT,
                provider_subject="ms-sub-999",
                email="shared@example.com",
                email_verified=True,
                full_name="Shared Email User",
                profile_picture=None,
            )

    monkeypatch.setattr(
        "app.services.auth_service.get_oauth_provider",
        lambda _p: FakeMicrosoftProvider(),
    )
    ms_url = await auth_service.initiate_oauth_login(provider=OAuthProvider.MICROSOFT)
    ms_state = parse_qs(urlparse(ms_url).query)["state"][0]

    with pytest.raises(ConflictError, match="already exists"):
        await auth_service.handle_oauth_callback(
            provider=OAuthProvider.MICROSOFT, code="ms-code", state=ms_state
        )
