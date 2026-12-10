"""Idea management schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import UserSummary
from app.utils.enums import AIWorkflowStatus, IdeaStatus
from app.utils.validators import normalize_whitespace


class IdeaCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=255)
    description: str = Field(..., min_length=20, max_length=10000)
    department: str = Field(..., min_length=2, max_length=120)
    expected_impact: str = Field(..., min_length=10, max_length=5000)
    pain_area: str | None = Field(default=None, max_length=5000)
    is_draft: bool = Field(default=False)

    @field_validator("title", "department")
    @classmethod
    def clean_short_text(cls, value: str) -> str:
        return normalize_whitespace(value)

    @field_validator("description", "expected_impact")
    @classmethod
    def clean_long_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned


class IdeaUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=5, max_length=255)
    description: str | None = Field(default=None, min_length=20, max_length=10000)
    department: str | None = Field(default=None, min_length=2, max_length=120)
    expected_impact: str | None = Field(default=None, min_length=10, max_length=5000)
    pain_area: str | None = Field(default=None, max_length=5000)

    @field_validator("title", "department")
    @classmethod
    def clean_short_text(cls, value: str | None) -> str | None:
        return normalize_whitespace(value) if value is not None else None

    @field_validator("description", "expected_impact")
    @classmethod
    def clean_long_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned


class IdeaAssignReviewerRequest(BaseModel):
    reviewer_id: UUID


class AIWorkflowRunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: AIWorkflowStatus
    trigger_type: str
    orchestration_strategy: str
    steps_completed: list[str]
    steps_failed: dict[str, str]
    providers_used: list[str]
    results_summary: dict[str, Any] | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class IdeaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idea_code: str
    title: str
    description: str
    department: str
    expected_impact: str
    pain_area: str | None = None
    submitted_by: UUID
    assigned_reviewer_id: UUID | None
    status: IdeaStatus
    latest_overall_score: float | None
    is_shared: bool = False
    is_deleted: bool
    submitted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    submitter: UserSummary | None = None
    assigned_reviewer: UserSummary | None = None
    ai_processing_status: AIWorkflowStatus | None = None
    latest_workflow_run: AIWorkflowRunSummary | None = None


class IdeaListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idea_code: str
    title: str
    department: str
    submitted_by: UUID
    assigned_reviewer_id: UUID | None
    status: IdeaStatus
    latest_overall_score: float | None
    is_shared: bool = False
    submitted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    submitter: UserSummary | None = None
    ai_processing_status: AIWorkflowStatus | None = None
