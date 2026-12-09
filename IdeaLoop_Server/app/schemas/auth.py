"""Authentication and OAuth schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.utils.enums import OAuthProvider, Role


class OAuthAccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    provider: OAuthProvider
    provider_email: EmailStr
    created_at: datetime


class AuthUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: EmailStr
    profile_picture: str | None
    is_active: bool
    is_verified: bool
    role: Role
    last_login_at: datetime | None
    created_at: datetime
    oauth_accounts: list[OAuthAccountResponse] = Field(default_factory=list)


class OAuthLoginInitResponse(BaseModel):
    provider: OAuthProvider
    authorization_url: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "Bearer"
    expires_in: int
    session_id: UUID
    user: AuthUserResponse


class RefreshTokenRequest(BaseModel):
    refresh_token: str | None = Field(
        default=None,
        description="Optional refresh token if not supplied via HttpOnly cookie",
    )


class LogoutRequest(BaseModel):
    refresh_token: str | None = Field(
        default=None,
        description="Optional refresh token if not supplied via HttpOnly cookie",
    )
