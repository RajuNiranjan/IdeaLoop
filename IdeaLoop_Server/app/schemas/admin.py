"""Administrative, audit log, and configuration schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.utils.enums import AuditAction


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_id: UUID | None
    action: AuditAction
    entity_type: str
    entity_id: str | None
    before_state: dict[str, Any] | None
    after_state: dict[str, Any] | None
    metadata_info: dict[str, Any] | None
    ip_address: str | None
    request_id: str | None
    created_at: datetime


class AppConfigUpdate(BaseModel):
    value: dict[str, Any]
    description: str | None = Field(default=None, max_length=1000)


class AppConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    key: str
    value: dict[str, Any]
    description: str | None
    updated_by: UUID | None
    updated_at: datetime


class AIConfigUpdate(BaseModel):
    ai_enabled: bool | None = None
    active_provider: str | None = Field(default=None, min_length=2, max_length=50)
    base_url: str | None = Field(default=None, max_length=500)
    evaluation_model: str | None = Field(default=None, min_length=2, max_length=100)
    embedding_model: str | None = Field(default=None, min_length=2, max_length=100)
    similarity_high_threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    similarity_medium_threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    weights: dict[str, float] | None = None
    auto_ai_on_submit: bool | None = None
