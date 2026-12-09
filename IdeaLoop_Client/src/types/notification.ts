export type NotificationType =
  | "IDEA_SUBMITTED"
  | "EVALUATION_COMPLETED"
  | "DUPLICATE_DETECTED"
  | "COMMENT_ADDED"
  | "REVIEW_ADDED"
  | "IDEA_APPROVED"
  | "REVISION_REQUESTED"
  | "STATUS_CHANGED"
  | "IMPLEMENTATION_ASSIGNED"
  | "MILESTONE_COMPLETED";

export interface NotificationItem {
  id: string;
  user_id: string;
  title: string;
  message: string;
  notification_type: NotificationType;
  reference_type: string | null;
  reference_id: string | null;
  is_read: boolean;
  created_at: string;
}
