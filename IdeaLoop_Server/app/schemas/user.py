"""User management schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.utils.enums import Role
from app.utils.validators import normalize_whitespace


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: EmailStr
    profile_picture: str | None = None
    role: Role


class UserResponse(BaseModel):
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
    updated_at: datetime


class UserProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    profile_picture: str | None = Field(default=None, max_length=2048)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = normalize_whitespace(value)
        if len(cleaned) < 2:
            raise ValueError("full_name must be at least 2 characters long.")
        return cleaned


class UserRoleUpdate(BaseModel):
    role: Role
    reason: str | None = Field(default=None, max_length=500)


class UserStatusUpdate(BaseModel):
    is_active: bool
    reason: str | None = Field(default=None, max_length=500)


class UserActivityResponse(BaseModel):
    user_id: UUID
    ideas_submitted_count: int
    comments_count: int
    reviews_count: int
    active_sessions_count: int
    last_login_at: datetime | None
