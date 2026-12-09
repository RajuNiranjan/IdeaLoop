"""Implementation project schemas."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.milestone import MilestoneResponse
from app.schemas.user import UserSummary
from app.utils.enums import ProjectStatus
from app.utils.validators import normalize_whitespace


class ImplementationCreate(BaseModel):
    idea_id: UUID
    owner_id: UUID
    title: str = Field(..., min_length=5, max_length=255)
    description: str = Field(..., min_length=10, max_length=5000)
    start_date: date | None = None
    target_completion_date: date | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return normalize_whitespace(value)


class ImplementationUpdate(BaseModel):
    owner_id: UUID | None = None
    title: str | None = Field(default=None, min_length=5, max_length=255)
    description: str | None = Field(default=None, min_length=10, max_length=5000)
    status: ProjectStatus | None = None
    start_date: date | None = None
    target_completion_date: date | None = None
    actual_completion_date: date | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        return normalize_whitespace(value) if value is not None else None


class ImplementationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idea_id: UUID
    owner_id: UUID
    title: str
    description: str
    status: ProjectStatus
    start_date: date | None
    target_completion_date: date | None
    actual_completion_date: date | None
    progress_percentage: float
    created_at: datetime
    updated_at: datetime
    owner: UserSummary | None = None
    milestones: list[MilestoneResponse] = Field(default_factory=list)
