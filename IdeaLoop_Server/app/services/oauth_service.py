"""Google and Microsoft OAuth 2.0 / OpenID Connect provider services with JWKS verification."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
import time
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt
from jwt import PyJWKSet

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ExternalServiceUnavailableError
from app.utils.enums import OAuthProvider


@dataclass(frozen=True)
class VerifiedOAuthIdentity:
    provider: OAuthProvider
    provider_subject: str
    email: str
    email_verified: bool
    full_name: str
    profile_picture: str | None


class JWKSCache:
    """In-memory JWKS cache with TTL and kid-miss refresh."""

    def __init__(self, ttl_seconds: int = 3600) -> None:
        self._ttl_seconds = ttl_seconds
        self._cache: dict[str, tuple[float, PyJWKSet]] = {}

    async def get_signing_key(self, jwks_uri: str, token: str) -> Any:
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        if not kid:
            raise AuthenticationError("ID token header missing 'kid'")

        now = time.monotonic()
        cached = self._cache.get(jwks_uri)
        if cached is not None and (now - cached[0]) < self._ttl_seconds:
            key = self._find_key(cached[1], kid)
            if key is not None:
                return key

        jwk_set = await self._fetch_jwks(jwks_uri)
        self._cache[jwks_uri] = (now, jwk_set)
        key = self._find_key(jwk_set, kid)
        if key is None:
            raise AuthenticationError("Unable to find matching JWKS signing key for ID token")
        return key

    @staticmethod
    def _find_key(jwk_set: PyJWKSet, kid: str) -> Any | None:
        for jwk in jwk_set.keys:
            if jwk.key_id == kid:
                return jwk.key
        return None

    @staticmethod
    async def _fetch_jwks(jwks_uri: str) -> PyJWKSet:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(jwks_uri)
                response.raise_for_status()
                return PyJWKSet.from_dict(response.json())
        except httpx.HTTPError as exc:
            raise ExternalServiceUnavailableError(
                f"Failed to fetch provider JWKS keys: {exc}"
            ) from exc


_jwks_cache = JWKSCache()


class BaseOAuthProvider(ABC):
    provider: OAuthProvider

    @abstractmethod
    def is_configured(self) -> bool:
        ...

    @abstractmethod
    def build_authorization_url(self, *, state: str, nonce: str) -> str:
        ...

    @abstractmethod
    async def exchange_code_and_verify(
        self, *, code: str, expected_nonce: str
    ) -> VerifiedOAuthIdentity:
        ...


class GoogleOAuthProvider(BaseOAuthProvider):
    provider = OAuthProvider.GOOGLE
    AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
    TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
    JWKS_URI = "https://www.googleapis.com/oauth2/v3/certs"
    USERINFO_ENDPOINT = "https://openidconnect.googleapis.com/v1/userinfo"
    VALID_ISSUERS = ("https://accounts.google.com", "accounts.google.com")

    def is_configured(self) -> bool:
        return settings.is_google_oauth_configured

    def _ensure_configured(self) -> None:
        if not self.is_configured():
            raise ExternalServiceUnavailableError(
                "Google OAuth is not configured. Set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, and GOOGLE_REDIRECT_URI."
            )

    def build_authorization_url(self, *, state: str, nonce: str) -> str:
        self._ensure_configured()
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "nonce": nonce,
            "access_type": "offline",
            "prompt": "select_account",
        }
        return f"{self.AUTH_ENDPOINT}?{urlencode(params)}"

    async def exchange_code_and_verify(
        self, *, code: str, expected_nonce: str
    ) -> VerifiedOAuthIdentity:
        self._ensure_configured()
        async with httpx.AsyncClient(timeout=15.0) as client:
            token_resp = await client.post(
                self.TOKEN_ENDPOINT,
                data={
                    "code": code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                    "grant_type": "authorization_code",
                },
            )
            if token_resp.status_code != 200:
                raise AuthenticationError("Google authorization code exchange failed")
            token_data = token_resp.json()

        id_token = token_data.get("id_token")
        if not id_token:
            raise AuthenticationError("Google token response did not include an ID token")

        signing_key = await _jwks_cache.get_signing_key(self.JWKS_URI, id_token)
        try:
            claims = jwt.decode(
                id_token,
                signing_key,
                algorithms=["RS256"],
                audience=settings.GOOGLE_CLIENT_ID,
                leeway=60,
                options={
                    "require": ["sub", "iss", "aud", "exp", "iat"],
                    "verify_signature": True,
                    "verify_exp": True,
                    "verify_aud": True,
                },
            )
        except jwt.InvalidTokenError as exc:
            raise AuthenticationError(f"Google ID token verification failed: {exc}") from exc

        if claims.get("iss") not in self.VALID_ISSUERS:
            raise AuthenticationError("Google ID token issuer is invalid")

        if claims.get("nonce") != expected_nonce:
            raise AuthenticationError("Google ID token nonce mismatch")

        if claims.get("email_verified") is not True:
            raise AuthenticationError("Google account email is not verified")

        email = claims.get("email")
        subject = claims.get("sub")
        if not email or not subject:
            raise AuthenticationError("Google ID token missing required identity claims")

        full_name = claims.get("name") or email.split("@")[0]
        picture = claims.get("picture")

        # Retrieve authoritative userinfo if name/picture absent
        access_token = token_data.get("access_token")
        if access_token and (not claims.get("name") or not picture):
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    ui_resp = await client.get(
                        self.USERINFO_ENDPOINT,
                        headers={"Authorization": f"Bearer {access_token}"},
                    )
                    if ui_resp.status_code == 200:
                        ui_data = ui_resp.json()
                        full_name = ui_data.get("name") or full_name
                        picture = ui_data.get("picture") or picture
            except httpx.HTTPError:
                pass

        return VerifiedOAuthIdentity(
            provider=self.provider,
            provider_subject=str(subject),
            email=str(email).lower(),
            email_verified=True,
            full_name=str(full_name),
            profile_picture=str(picture) if picture else None,
        )


class MicrosoftOAuthProvider(BaseOAuthProvider):
    provider = OAuthProvider.MICROSOFT
    GRAPH_ME_ENDPOINT = "https://graph.microsoft.com/v1.0/me"

    def is_configured(self) -> bool:
        return settings.is_microsoft_oauth_configured

    def _tenant(self) -> str:
        return settings.MICROSOFT_TENANT_ID.strip() or "common"

    def _ensure_configured(self) -> None:
        if not self.is_configured():
            raise ExternalServiceUnavailableError(
                "Microsoft OAuth is not configured. Set MICROSOFT_CLIENT_ID, MICROSOFT_CLIENT_SECRET, and MICROSOFT_REDIRECT_URI."
            )

    def build_authorization_url(self, *, state: str, nonce: str) -> str:
        self._ensure_configured()
        tenant = self._tenant()
        auth_endpoint = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize"
        params = {
            "client_id": settings.MICROSOFT_CLIENT_ID,
            "redirect_uri": settings.MICROSOFT_REDIRECT_URI,
            "response_type": "code",
            "response_mode": "query",
            "scope": "openid email profile User.Read",
            "state": state,
            "nonce": nonce,
            "prompt": "select_account",
        }
        return f"{auth_endpoint}?{urlencode(params)}"

    async def exchange_code_and_verify(
        self, *, code: str, expected_nonce: str
    ) -> VerifiedOAuthIdentity:
        self._ensure_configured()
        tenant = self._tenant()
        token_endpoint = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
        jwks_uri = f"https://login.microsoftonline.com/{tenant}/discovery/v2.0/keys"

        async with httpx.AsyncClient(timeout=15.0) as client:
            token_resp = await client.post(
                token_endpoint,
                data={
                    "client_id": settings.MICROSOFT_CLIENT_ID,
                    "client_secret": settings.MICROSOFT_CLIENT_SECRET,
                    "code": code,
                    "redirect_uri": settings.MICROSOFT_REDIRECT_URI,
                    "grant_type": "authorization_code",
                    "scope": "openid email profile User.Read",
                },
            )
            if token_resp.status_code != 200:
                raise AuthenticationError("Microsoft authorization code exchange failed")
            token_data = token_resp.json()

        id_token = token_data.get("id_token")
        if not id_token:
            raise AuthenticationError("Microsoft token response did not include an ID token")

        signing_key = await _jwks_cache.get_signing_key(jwks_uri, id_token)
        try:
            claims = jwt.decode(
                id_token,
                signing_key,
                algorithms=["RS256"],
                audience=settings.MICROSOFT_CLIENT_ID,
                leeway=60,
                options={
                    "require": ["sub", "iss", "aud", "exp", "iat", "tid"],
                    "verify_signature": True,
                    "verify_exp": True,
                    "verify_aud": True,
                },
            )
        except jwt.InvalidTokenError as exc:
            raise AuthenticationError(f"Microsoft ID token verification failed: {exc}") from exc

        tid = claims.get("tid")
        if not tid:
            raise AuthenticationError("Microsoft ID token missing tenant ID ('tid')")

        # Enforce specific tenant if configured explicitly (not multi-tenant aliases)
        if tenant not in {"common", "organizations", "consumers"} and tid != tenant:
            raise AuthenticationError("Microsoft tenant mismatch")

        expected_issuer = f"https://login.microsoftonline.com/{tid}/v2.0"
        if claims.get("iss") != expected_issuer:
            raise AuthenticationError("Microsoft ID token issuer is invalid")

        if claims.get("nonce") != expected_nonce:
            raise AuthenticationError("Microsoft ID token nonce mismatch")

        subject = claims.get("sub")
        email = claims.get("email") or claims.get("preferred_username")
        full_name = claims.get("name")

        # Enrich from Graph /me only after ID token cryptographic verification succeeds
        access_token = token_data.get("access_token")
        if access_token and (not email or not full_name):
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    me_resp = await client.get(
                        self.GRAPH_ME_ENDPOINT,
                        headers={"Authorization": f"Bearer {access_token}"},
                    )
                    if me_resp.status_code == 200:
                        me_data = me_resp.json()
                        email = email or me_data.get("mail") or me_data.get("userPrincipalName")
                        full_name = full_name or me_data.get("displayName")
            except httpx.HTTPError:
                pass

        if not subject or not email:
            raise AuthenticationError("Microsoft ID token missing required subject or email claims")

        # Microsoft only guarantees email ownership when xms_edov is truthy (or explicit verified email claim)
        email_verified = bool(claims.get("xms_edov"))

        return VerifiedOAuthIdentity(
            provider=self.provider,
            provider_subject=str(subject),
            email=str(email).lower(),
            email_verified=email_verified,
            full_name=str(full_name or str(email).split("@")[0]),
            profile_picture=None,
        )


def get_oauth_provider(provider: OAuthProvider) -> BaseOAuthProvider:
    if provider == OAuthProvider.GOOGLE:
        return GoogleOAuthProvider()
    if provider == OAuthProvider.MICROSOFT:
        return MicrosoftOAuthProvider()
    raise AuthenticationError(f"Unsupported OAuth provider: {provider}")
