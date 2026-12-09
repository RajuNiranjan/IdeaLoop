"""Dashboard analytics schemas."""

from pydantic import BaseModel

from app.utils.enums import IdeaStatus


class StatusStatItem(BaseModel):
    status: IdeaStatus
    count: int


class DepartmentStatItem(BaseModel):
    department: str
    count: int
    approved_count: int
    average_score: float | None


class ImpactUnitSummary(BaseModel):
    unit: str
    metrics_count: int
    total_baseline: float
    total_planned: float
    total_realised: float
    realisation_rate_percentage: float | None


class ImpactDashboardResponse(BaseModel):
    total_projects: int
    completed_projects: int
    in_progress_projects: int
    average_progress_percentage: float
    total_metrics: int
    metrics_with_actuals: int
    by_unit: list[ImpactUnitSummary]


class DashboardOverviewResponse(BaseModel):
    scope: str
    total_ideas: int
    submitted_ideas: int
    under_review_ideas: int
    needs_revision_ideas: int
    approved_ideas: int
    parked_ideas: int
    rejected_ideas: int
    in_implementation_ideas: int
    completed_ideas: int
    approval_rate_percentage: float
    average_evaluation_score: float | None
    total_implementation_projects: int
    planned_impact_metrics_count: int
    realised_impact_metrics_count: int
