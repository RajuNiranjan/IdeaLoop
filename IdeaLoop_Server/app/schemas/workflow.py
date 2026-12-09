"""Workflow decision and status history schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import UserSummary
from app.utils.enums import IdeaStatus


class WorkflowDecisionRequest(BaseModel):
    new_status: IdeaStatus
    reason: str | None = Field(default=None, max_length=2000)


class StatusHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idea_id: UUID
    previous_status: IdeaStatus | None
    new_status: IdeaStatus
    changed_by: UUID
    reason: str | None
    created_at: datetime
    changer: UserSummary | None = None
