"""AI improvement suggestion schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ImprovementSuggestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idea_id: UUID
    generated_by: UUID | None
    mvp_recommendations: list[str]
    scope_reduction_suggestions: list[str]
    technical_improvements: list[str]
    potential_risks: list[str]
    edge_cases: list[str]
    missing_requirements: list[str]
    success_metrics: list[str]
    suggested_implementation_approach: str
    ai_model: str
    prompt_version: str
    created_at: datetime
