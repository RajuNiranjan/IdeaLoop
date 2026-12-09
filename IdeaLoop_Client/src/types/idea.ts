import type { UserSummary } from "./user";

export type IdeaStatus =
  | "SUBMITTED"
  | "UNDER_REVIEW"
  | "NEEDS_REVISION"
  | "APPROVED"
  | "PARKED"
  | "IN_IMPLEMENTATION"
  | "COMPLETED"
  | "REJECTED";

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
  is_deleted: boolean;
  submitted_at: string;
  created_at: string;
  updated_at: string;
  submitter: UserSummary | null;
  assigned_reviewer: UserSummary | null;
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
  submitted_at: string;
  created_at: string;
  updated_at: string;
  submitter: UserSummary | null;
}

export interface IdeaCreateRequest {
  title: string;
  description: string;
  department: string;
  expected_impact: string;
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
  sort_by?: "created_at" | "score";
  sort_order?: "asc" | "desc";
  own_only?: boolean;
}
