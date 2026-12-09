import type { IdeaStatus } from "./idea";
import type { UserSummary } from "./user";

export type ReviewRecommendation =
  | "APPROVE"
  | "REQUEST_REVISION"
  | "PARK"
  | "REJECT"
  | "COMMENT";

export interface IdeaComment {
  id: string;
  idea_id: string;
  user_id: string;
  comment: string;
  created_at: string;
  updated_at: string;
  author: UserSummary | null;
}

export interface IdeaReview {
  id: string;
  idea_id: string;
  reviewer_id: string;
  recommendation: ReviewRecommendation;
  feedback: string;
  created_at: string;
  reviewer: UserSummary | null;
}

export interface IdeaStatusHistory {
  id: string;
  idea_id: string;
  previous_status: IdeaStatus | null;
  new_status: IdeaStatus;
  changed_by: string;
  reason: string | null;
  created_at: string;
  changer: UserSummary | null;
}

export interface CreateCommentRequest {
  comment: string;
}

export interface CreateReviewRequest {
  recommendation: ReviewRecommendation;
  feedback: string;
}

export interface WorkflowDecisionRequest {
  new_status: IdeaStatus;
  reason?: string;
}
