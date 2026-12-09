"""Administrative, audit log, and configuration schemas."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.utils.enums import AIWorkflowStatus, AuditAction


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
    orchestration_strategy: Literal["fallback", "multi_provider", "primary_only"] | None = None


class AIProviderItemResponse(BaseModel):
    id: str
    label: str
    description: str
    enabled: bool
    has_api_key: bool
    is_available: bool
    priority: int
    model: str
    embedding_model: str | None = None
    supports_embeddings: bool


class AIProvidersOverviewResponse(BaseModel):
    ai_enabled: bool
    auto_ai_on_submit: bool
    orchestration_strategy: str
    providers: list[AIProviderItemResponse]


class AIProviderSettingUpdate(BaseModel):
    enabled: bool | None = None
    priority: int | None = Field(default=None, ge=1, le=100)
    model: str | None = Field(default=None, min_length=1, max_length=120)
    embedding_model: str | None = Field(default=None, max_length=120)


class AIProvidersUpdateRequest(BaseModel):
    ai_enabled: bool | None = None
    auto_ai_on_submit: bool | None = None
    orchestration_strategy: Literal["fallback", "multi_provider", "primary_only"] | None = None
    providers: dict[str, AIProviderSettingUpdate] | None = None


class SSOProviderStatusResponse(BaseModel):
    id: str
    label: str
    enabled: bool
    configured: bool
    available: bool


class SSOConfigResponse(BaseModel):
    google_enabled: bool
    microsoft_enabled: bool
    providers: dict[str, SSOProviderStatusResponse]


class SSOConfigUpdateRequest(BaseModel):
    google_enabled: bool | None = None
    microsoft_enabled: bool | None = None


class AIWorkflowRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idea_id: UUID
    triggered_by: UUID | None
    trigger_type: str
    status: AIWorkflowStatus
    orchestration_strategy: str
    steps_completed: list[str]
    steps_failed: dict[str, str]
    providers_used: list[str]
    results_summary: dict[str, Any] | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class AIExecutionLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workflow_run_id: UUID | None
    idea_id: UUID | None
    provider: str
    model: str
    operation: str
    status: str
    latency_ms: int | None
    tokens_used: int | None
    error_message: str | None
    created_at: datetime


class ProviderUsageStats(BaseModel):
    provider: str
    total_calls: int
    success_calls: int
    failed_calls: int
    avg_latency_ms: float | None = None
    total_tokens: int


class AIExecutionLogsOverviewResponse(BaseModel):
    logs: list[AIExecutionLogResponse]
    provider_usage: list[ProviderUsageStats]
