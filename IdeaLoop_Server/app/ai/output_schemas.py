"""Strict Pydantic v2 schemas for validating LLM structured outputs."""

from pydantic import BaseModel, Field, field_validator


def _ensure_non_empty_list_items(items: list[str]) -> list[str]:
    return [item.strip() for item in items if item and item.strip()]


class AIEvaluationOutput(BaseModel):
    feasibility_score: float = Field(..., ge=0.0, le=10.0)
    business_impact_score: float = Field(..., ge=0.0, le=10.0)
    cost_effort_score: float = Field(..., ge=0.0, le=10.0)
    strategic_alignment_score: float = Field(..., ge=0.0, le=10.0)
    innovation_score: float = Field(default=0.0, ge=0.0, le=10.0)

    feasibility_rationale: str = Field(..., min_length=10)
    business_impact_rationale: str = Field(..., min_length=10)
    cost_effort_rationale: str = Field(..., min_length=10)
    strategic_alignment_rationale: str = Field(..., min_length=10)
    innovation_rationale: str = Field(default="")

    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)

    @field_validator("strengths", "weaknesses", "risks", "missing_information")
    @classmethod
    def clean_items(cls, value: list[str]) -> list[str]:
        return _ensure_non_empty_list_items(value)


class AIImprovementOutput(BaseModel):
    mvp_recommendations: list[str] = Field(default_factory=list)
    scope_reduction_suggestions: list[str] = Field(default_factory=list)
    technical_improvements: list[str] = Field(default_factory=list)
    potential_risks: list[str] = Field(default_factory=list)
    edge_cases: list[str] = Field(default_factory=list)
    missing_requirements: list[str] = Field(default_factory=list)
    success_metrics: list[str] = Field(default_factory=list)
    suggested_implementation_approach: str = Field(..., min_length=20)

    @field_validator(
        "mvp_recommendations",
        "scope_reduction_suggestions",
        "technical_improvements",
        "potential_risks",
        "edge_cases",
        "missing_requirements",
        "success_metrics",
    )
    @classmethod
    def clean_items(cls, value: list[str]) -> list[str]:
        return _ensure_non_empty_list_items(value)


class AIDuplicateExplanationOutput(BaseModel):
    overlap_summary: str = Field(..., min_length=15)
    shared_capabilities: list[str] = Field(default_factory=list)
    key_differences: list[str] = Field(default_factory=list)
    is_likely_duplicate: bool

    @field_validator("shared_capabilities", "key_differences")
    @classmethod
    def clean_items(cls, value: list[str]) -> list[str]:
        return _ensure_non_empty_list_items(value)
