"""Idea review schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import UserSummary
from app.utils.enums import ReviewRecommendation


class ReviewCreate(BaseModel):
    recommendation: ReviewRecommendation
    feedback: str = Field(..., min_length=5, max_length=5000)

    @field_validator("feedback")
    @classmethod
    def clean_feedback(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("Feedback must be at least 5 characters.")
        return cleaned


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idea_id: UUID
    reviewer_id: UUID
    recommendation: ReviewRecommendation
    feedback: str
    created_at: datetime
    reviewer: UserSummary | None = None
