"""Cryptographic helpers for JWT access tokens, refresh tokens, and OAuth state/nonce."""

import hashlib
import hmac
import secrets
from typing import Any
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import settings
from app.core.exceptions import AuthenticationError
from app.utils.datetime import add_minutes, utc_now

_argon2_hasher = PasswordHasher()


def generate_secure_token(nbytes: int = 48) -> str:
    """Generate a URL-safe cryptographically random token."""
    return secrets.token_urlsafe(nbytes)


def hash_token_sha256(raw_token: str) -> str:
    """Hash a high-entropy token (refresh token or OAuth state) deterministically with SHA-256."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def hash_secret_argon2(secret_value: str) -> str:
    """Hash a secret using Argon2id."""
    return _argon2_hasher.hash(secret_value)


def verify_secret_argon2(hashed_value: str, plain_value: str) -> bool:
    """Verify an Argon2id hashed secret."""
    try:
        return _argon2_hasher.verify(hashed_value, plain_value)
    except VerifyMismatchError:
        return False


def constant_time_compare(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def create_access_token(
    *,
    user_id: UUID,
    session_id: UUID,
    role: str,
    expires_minutes: int | None = None,
) -> tuple[str, dict[str, Any]]:
    """Create a signed JWT access token and return (encoded_jwt, claims)."""
    now = utc_now()
    ttl = expires_minutes if expires_minutes is not None else settings.ACCESS_TOKEN_EXPIRE_MINUTES
    exp = add_minutes(now, ttl)
    jti = str(uuid4())

    claims: dict[str, Any] = {
        "sub": str(user_id),
        "token_type": "access",
        "sid": str(session_id),
        "role": role,
        "jti": jti,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    encoded = jwt.encode(claims, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded, claims


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and strictly validate a custom JWT access token."""
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            options={
                "require": ["sub", "exp", "iat", "jti", "sid", "token_type", "iss", "aud"],
                "verify_signature": True,
                "verify_exp": True,
                "verify_iss": True,
                "verify_aud": True,
            },
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Access token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid access token") from exc

    if payload.get("token_type") != "access":
        raise AuthenticationError("Invalid token type")

    return payload
