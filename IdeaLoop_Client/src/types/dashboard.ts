import type { IdeaStatus } from "./idea";

export interface DashboardOverview {
  scope: string;
  total_ideas: number;
  submitted_ideas: number;
  under_review_ideas: number;
  needs_revision_ideas: number;
  approved_ideas: number;
  parked_ideas: number;
  rejected_ideas: number;
  in_implementation_ideas: number;
  completed_ideas: number;
  approval_rate_percentage: number;
  average_evaluation_score: number | null;
  total_implementation_projects: number;
  planned_impact_metrics_count: number;
  realised_impact_metrics_count: number;
}

export interface DepartmentStat {
  department: string;
  count: number;
  approved_count: number;
  average_score: number | null;
}

export interface StatusStat {
  status: IdeaStatus;
  count: number;
}

export interface ImpactUnitSummary {
  unit: string;
  metrics_count: number;
  total_baseline: number;
  total_planned: number;
  total_realised: number;
  realisation_rate_percentage: number | null;
}

export interface ImpactDashboard {
  total_projects: number;
  completed_projects: number;
  in_progress_projects: number;
  average_progress_percentage: number;
  total_metrics: number;
  metrics_with_actuals: number;
  by_unit: ImpactUnitSummary[];
}
