import type { UserSummary } from "./user";

export type ProjectStatus =
  | "NOT_STARTED"
  | "IN_PROGRESS"
  | "ON_HOLD"
  | "COMPLETED"
  | "CANCELLED";

export type MilestoneStatus = "PENDING" | "IN_PROGRESS" | "COMPLETED" | "BLOCKED";

export interface ImplementationMilestone {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  status: MilestoneStatus;
  due_date: string | null;
  completed_at: string | null;
  sequence: number;
  created_at: string;
  updated_at: string;
}

export interface ImplementationProject {
  id: string;
  idea_id: string;
  owner_id: string;
  title: string;
  description: string;
  status: ProjectStatus;
  start_date: string | null;
  target_completion_date: string | null;
  actual_completion_date: string | null;
  progress_percentage: number;
  created_at: string;
  updated_at: string;
  owner: UserSummary | null;
  milestones: ImplementationMilestone[];
}

export interface CreateImplementationRequest {
  idea_id: string;
  owner_id: string;
  title: string;
  description: string;
  start_date?: string | null;
  target_completion_date?: string | null;
}

export interface UpdateImplementationRequest {
  owner_id?: string;
  title?: string;
  description?: string;
  status?: ProjectStatus;
  start_date?: string | null;
  target_completion_date?: string | null;
  actual_completion_date?: string | null;
}

export interface CreateMilestoneRequest {
  title: string;
  description?: string | null;
  due_date?: string | null;
  sequence: number;
}

export interface UpdateMilestoneRequest {
  title?: string;
  description?: string | null;
  status?: MilestoneStatus;
  due_date?: string | null;
  sequence?: number;
}

export interface ImpactMetric {
  id: string;
  project_id: string;
  metric_name: string;
  metric_description: string | null;
  unit: string;
  baseline_value: number;
  planned_value: number;
  actual_value: number | null;
  measurement_period: string;
  recorded_by: string;
  recorded_at: string;
  updated_at: string;
}

export interface CreateImpactMetricRequest {
  metric_name: string;
  metric_description?: string | null;
  unit: string;
  baseline_value: number;
  planned_value: number;
  actual_value?: number | null;
  measurement_period: string;
}

export interface UpdateImpactMetricRequest {
  metric_name?: string;
  metric_description?: string | null;
  unit?: string;
  baseline_value?: number;
  planned_value?: number;
  actual_value?: number | null;
  measurement_period?: string;
}
