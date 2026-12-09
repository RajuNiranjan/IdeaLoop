"""Idea comment schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import UserSummary


class CommentCreate(BaseModel):
    comment: str = Field(..., min_length=1, max_length=4000)

    @field_validator("comment")
    @classmethod
    def clean_comment(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Comment must not be empty.")
        return cleaned


class CommentUpdate(BaseModel):
    comment: str = Field(..., min_length=1, max_length=4000)

    @field_validator("comment")
    @classmethod
    def clean_comment(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Comment must not be empty.")
        return cleaned


class CommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idea_id: UUID
    user_id: UUID
    comment: str
    created_at: datetime
    updated_at: datetime
    author: UserSummary | None = None
