"""Business impact metric schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.validators import normalize_whitespace


class ImpactMetricCreate(BaseModel):
    metric_name: str = Field(..., min_length=2, max_length=200)
    metric_description: str | None = Field(default=None, max_length=2000)
    unit: str = Field(..., min_length=1, max_length=64)
    baseline_value: float = Field(default=0.0)
    planned_value: float
    actual_value: float | None = None
    measurement_period: str = Field(..., min_length=2, max_length=100)

    @field_validator("metric_name", "unit", "measurement_period")
    @classmethod
    def clean_text(cls, value: str) -> str:
        return normalize_whitespace(value)


class ImpactMetricUpdate(BaseModel):
    metric_name: str | None = Field(default=None, min_length=2, max_length=200)
    metric_description: str | None = Field(default=None, max_length=2000)
    unit: str | None = Field(default=None, min_length=1, max_length=64)
    baseline_value: float | None = None
    planned_value: float | None = None
    actual_value: float | None = None
    measurement_period: str | None = Field(default=None, min_length=2, max_length=100)

    @field_validator("metric_name", "unit", "measurement_period")
    @classmethod
    def clean_text(cls, value: str | None) -> str | None:
        return normalize_whitespace(value) if value is not None else None


class ImpactMetricResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    metric_name: str
    metric_description: str | None
    unit: str
    baseline_value: float
    planned_value: float
    actual_value: float | None
    measurement_period: str
    recorded_by: UUID
    recorded_at: datetime
    updated_at: datetime
