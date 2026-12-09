"""Implementation milestone schemas."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.enums import MilestoneStatus
from app.utils.validators import normalize_whitespace


class MilestoneCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=3000)
    due_date: date | None = None
    sequence: int = Field(default=1, ge=1, le=1000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return normalize_whitespace(value)


class MilestoneUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=3000)
    status: MilestoneStatus | None = None
    due_date: date | None = None
    sequence: int | None = Field(default=None, ge=1, le=1000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        return normalize_whitespace(value) if value is not None else None


class MilestoneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    title: str
    description: str | None
    status: MilestoneStatus
    due_date: date | None
    completed_at: datetime | None
    sequence: int
    created_at: datetime
    updated_at: datetime
