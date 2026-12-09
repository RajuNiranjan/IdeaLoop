import type { UserSummary } from "./user";

export type IdeaStatus =
  | "DRAFT"
  | "SUBMITTED"
  | "UNDER_REVIEW"
  | "NEEDS_REVISION"
  | "APPROVED"
  | "PARKED"
  | "IN_IMPLEMENTATION"
  | "COMPLETED"
  | "REJECTED";

export type AIWorkflowStatus =
  | "NOT_STARTED"
  | "PENDING"
  | "RUNNING"
  | "COMPLETED"
  | "PARTIAL"
  | "FAILED";

export interface AIWorkflowRunSummary {
  id: string;
  status: AIWorkflowStatus;
  trigger_type: string;
  orchestration_strategy: string;
  steps_completed: string[];
  steps_failed: Record<string, string>;
  providers_used: string[];
  results_summary: Record<string, unknown> | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface Idea {
  id: string;
  idea_code: string;
  title: string;
  description: string;
  department: string;
  expected_impact: string;
  submitted_by: string;
  assigned_reviewer_id: string | null;
  status: IdeaStatus;
  latest_overall_score: number | null;
  is_shared?: boolean;
  is_deleted: boolean;
  submitted_at: string | null;
  created_at: string;
  updated_at: string;
  submitter: UserSummary | null;
  assigned_reviewer: UserSummary | null;
  ai_processing_status?: AIWorkflowStatus | null;
  latest_workflow_run?: AIWorkflowRunSummary | null;
}

export interface IdeaListItem {
  id: string;
  idea_code: string;
  title: string;
  department: string;
  submitted_by: string;
  assigned_reviewer_id: string | null;
  status: IdeaStatus;
  latest_overall_score: number | null;
  is_shared?: boolean;
  submitted_at: string | null;
  created_at: string;
  updated_at: string;
  submitter: UserSummary | null;
  ai_processing_status?: AIWorkflowStatus | null;
}

export interface IdeaCreateRequest {
  title: string;
  description: string;
  department: string;
  expected_impact: string;
  is_draft?: boolean;
}

export interface IdeaUpdateRequest {
  title?: string;
  description?: string;
  department?: string;
  expected_impact?: string;
}

export interface IdeaListFilters {
  page?: number;
  page_size?: number;
  status?: IdeaStatus | "";
  department?: string;
  submitted_by?: string;
  search?: string;
  sort_by?: "created_at" | "score" | "title" | "status" | "submitted_at" | "department";
  sort_order?: "asc" | "desc";
  own_only?: boolean;
  drafts_only?: boolean;
}
