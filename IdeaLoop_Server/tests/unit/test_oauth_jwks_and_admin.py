"""Unit & API tests for cryptographic JWKS OAuth ID token verification, account linking, and SUPERADMIN config."""

from datetime import timedelta
import json

from cryptography.hazmat.primitives.asymmetric import rsa
import httpx
import jwt
import pytest

from app.core.config import settings
from app.core.exceptions import AuthenticationError
from app.services.auth_service import AuthService
from app.services.oauth_service import GoogleOAuthProvider, MicrosoftOAuthProvider, _jwks_cache
from app.utils.datetime import utc_now
from app.utils.enums import OAuthProvider
from tests.conftest import auth_headers_for


def _generate_rsa_jwk_and_private_key(kid: str):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    public_jwk["kid"] = kid
    public_jwk["use"] = "sig"
    public_jwk["alg"] = "RS256"
    return private_key, {"keys": [public_jwk]}


@pytest.mark.asyncio
async def test_google_id_token_jwks_cryptographic_verification(monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-google-client")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "test-google-secret")
    monkeypatch.setattr(settings, "GOOGLE_REDIRECT_URI", "http://localhost:8000/api/v1/auth/google/callback")

    private_key, jwks_payload = _generate_rsa_jwk_and_private_key("google-kid-1")
    now = utc_now()
    valid_id_token = jwt.encode(
        {
            "sub": "google-user-123",
            "iss": "https://accounts.google.com",
            "aud": "test-google-client",
            "nonce": "expected-nonce-xyz",
            "email": "employee@company.com",
            "email_verified": True,
            "name": "Jane Innovator",
            "iat": int((now + timedelta(seconds=5)).timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "google-kid-1"},
    )

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, data=None):
            return httpx.Response(
                200,
                json={"id_token": valid_id_token, "access_token": "provider-token"},
                request=httpx.Request("POST", url),
            )

        async def get(self, url, headers=None):
            return httpx.Response(
                200,
                json=jwks_payload,
                request=httpx.Request("GET", url),
            )

    _jwks_cache._cache.clear()
    monkeypatch.setattr("app.services.oauth_service.httpx.AsyncClient", FakeAsyncClient)

    provider = GoogleOAuthProvider()
    identity = await provider.exchange_code_and_verify(
        code="auth-code", expected_nonce="expected-nonce-xyz"
    )
    assert identity.provider == OAuthProvider.GOOGLE
    assert identity.provider_subject == "google-user-123"
    assert identity.email == "employee@company.com"

    # Nonce mismatch must be rejected
    with pytest.raises(AuthenticationError, match="nonce mismatch"):
        await provider.exchange_code_and_verify(
            code="auth-code", expected_nonce="wrong-nonce"
        )


@pytest.mark.asyncio
async def test_microsoft_id_token_tenant_validation(monkeypatch):
    monkeypatch.setattr(settings, "MICROSOFT_CLIENT_ID", "test-ms-client")
    monkeypatch.setattr(settings, "MICROSOFT_CLIENT_SECRET", "test-ms-secret")
    monkeypatch.setattr(settings, "MICROSOFT_REDIRECT_URI", "http://localhost:8000/api/v1/auth/microsoft/callback")
    monkeypatch.setattr(settings, "MICROSOFT_TENANT_ID", "tenant-abc-123")

    private_key, jwks_payload = _generate_rsa_jwk_and_private_key("ms-kid-1")
    now = utc_now()
    ms_id_token = jwt.encode(
        {
            "sub": "ms-user-456",
            "tid": "tenant-abc-123",
            "iss": "https://login.microsoftonline.com/tenant-abc-123/v2.0",
            "aud": "test-ms-client",
            "nonce": "ms-nonce-1",
            "preferred_username": "dev@company.com",
            "name": "Dev Microsoft",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "ms-kid-1"},
    )

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, data=None):
            return httpx.Response(
                200,
                json={"id_token": ms_id_token, "access_token": "ms-access"},
                request=httpx.Request("POST", url),
            )

        async def get(self, url, headers=None):
            return httpx.Response(
                200,
                json=jwks_payload,
                request=httpx.Request("GET", url),
            )

    _jwks_cache._cache.clear()
    monkeypatch.setattr("app.services.oauth_service.httpx.AsyncClient", FakeAsyncClient)

    provider = MicrosoftOAuthProvider()
    identity = await provider.exchange_code_and_verify(
        code="ms-code", expected_nonce="ms-nonce-1"
    )
    assert identity.provider == OAuthProvider.MICROSOFT
    assert identity.provider_subject == "ms-user-456"
    assert identity.email == "dev@company.com"


@pytest.mark.asyncio
async def test_superadmin_config_endpoints(client, admin_user, superadmin_user):
    # ADMIN cannot access SUPERADMIN config endpoints
    forbidden = await client.put(
        "/api/v1/admin/ai-config",
        headers=auth_headers_for(admin_user),
        json={"evaluation_model": "gpt-4o"},
    )
    assert forbidden.status_code == 403

    # SUPERADMIN can update AI config
    ok = await client.put(
        "/api/v1/admin/ai-config",
        headers=auth_headers_for(superadmin_user),
        json={
            "evaluation_model": "gpt-4o",
            "similarity_high_threshold": 0.85,
            "similarity_medium_threshold": 0.68,
        },
    )
    assert ok.status_code == 200
    assert ok.json()["data"]["value"]["evaluation_model"] == "gpt-4o"

    list_cfg = await client.get(
        "/api/v1/admin/configs",
        headers=auth_headers_for(superadmin_user),
    )
    assert list_cfg.status_code == 200
    assert len(list_cfg.json()["data"]) == 1
