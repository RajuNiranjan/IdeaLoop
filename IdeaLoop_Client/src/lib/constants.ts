import type { IdeaStatus } from "@/types/idea";
import type { MilestoneStatus, ProjectStatus } from "@/types/implementation";
import type { RelationshipType } from "@/types/duplicate";
import type { ReviewRecommendation } from "@/types/review";

export const DEPARTMENTS = [
  "QA",
  "Dev",
  "DevOps",
  "DBA",
  "PMO",
  "Admin",
  "Software Engineering",
  "Platform & DevOps",
  "QA & Release Engineering",
  "Backend Engineering",
  "Security & Data Engineering",
  "Product & Design",
  "Delivery & Operations",
  "Workplace & Facilities",
] as const;

export const IDEA_STATUS_LABELS: Record<IdeaStatus, string> = {
  DRAFT: "Draft",
  SUBMITTED: "Submitted",
  UNDER_REVIEW: "Under Review",
  NEEDS_REVISION: "Needs Revision",
  APPROVED: "Approved",
  PARKED: "Parked",
  IN_IMPLEMENTATION: "In Implementation",
  COMPLETED: "Completed",
  REJECTED: "Rejected",
};

export const IDEA_STATUS_VARIANTS: Record<
  IdeaStatus,
  "default" | "info" | "warning" | "success" | "secondary" | "destructive"
> = {
  DRAFT: "secondary",
  SUBMITTED: "info",
  UNDER_REVIEW: "warning",
  NEEDS_REVISION: "warning",
  APPROVED: "success",
  PARKED: "secondary",
  IN_IMPLEMENTATION: "default",
  COMPLETED: "success",
  REJECTED: "destructive",
};

export const ALLOWED_WORKFLOW_TRANSITIONS: Record<IdeaStatus, IdeaStatus[]> = {
  DRAFT: ["SUBMITTED"],
  SUBMITTED: ["UNDER_REVIEW", "NEEDS_REVISION", "APPROVED", "PARKED", "REJECTED"],
  UNDER_REVIEW: ["NEEDS_REVISION", "APPROVED", "PARKED", "REJECTED"],
  NEEDS_REVISION: ["SUBMITTED", "UNDER_REVIEW", "APPROVED", "PARKED", "REJECTED"],
  APPROVED: ["IN_IMPLEMENTATION", "PARKED", "COMPLETED"],
  PARKED: ["UNDER_REVIEW", "APPROVED", "REJECTED"],
  IN_IMPLEMENTATION: ["COMPLETED", "PARKED"],
  COMPLETED: [],
  REJECTED: ["UNDER_REVIEW"],
};

export const REASON_REQUIRED_STATUSES: ReadonlySet<IdeaStatus> = new Set([
  "REJECTED",
  "NEEDS_REVISION",
]);

export const USER_EDITABLE_STATUSES: ReadonlySet<IdeaStatus> = new Set([
  "DRAFT",
]);

export const PROJECT_STATUS_LABELS: Record<ProjectStatus, string> = {
  NOT_STARTED: "Not Started",
  IN_PROGRESS: "In Progress",
  ON_HOLD: "On Hold",
  COMPLETED: "Completed",
  CANCELLED: "Cancelled",
};

export const MILESTONE_STATUS_LABELS: Record<MilestoneStatus, string> = {
  PENDING: "Pending",
  IN_PROGRESS: "In Progress",
  COMPLETED: "Completed",
  BLOCKED: "Blocked",
};

export const RELATIONSHIP_LABELS: Record<RelationshipType, string> = {
  POTENTIAL_DUPLICATE: "Potential Duplicate",
  OVERLAPPING: "Overlapping",
  RELATED: "Related",
  DUPLICATE_OF: "Duplicate Of",
  MERGED_INTO: "Merged Into",
};

export const REVIEW_RECOMMENDATION_LABELS: Record<ReviewRecommendation, string> = {
  APPROVE: "Approve",
  REQUEST_REVISION: "Request Revision",
  PARK: "Park",
  REJECT: "Reject",
  COMMENT: "Comment",
};
