"""AI Evaluation schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idea_id: UUID
    evaluated_by: UUID | None
    feasibility_score: float
    business_impact_score: float
    cost_effort_score: float
    strategic_alignment_score: float
    innovation_score: float | None = None
    overall_score: float
    feasibility_rationale: str
    business_impact_rationale: str
    cost_effort_rationale: str
    strategic_alignment_rationale: str
    innovation_rationale: str | None = None
    strengths: list[str]
    weaknesses: list[str]
    risks: list[str]
    missing_information: list[str]
    weights_used: dict[str, Any]
    ai_model: str
    prompt_version: str
    created_at: datetime
