import type { Role } from "./auth";

export interface UserSummary {
  id: string;
  full_name: string;
  email: string;
  profile_picture: string | null;
  role: Role;
}

export interface UserProfile {
  id: string;
  full_name: string;
  email: string;
  profile_picture: string | null;
  is_active: boolean;
  is_verified: boolean;
  role: Role;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface UserProfileUpdateRequest {
  full_name?: string;
  profile_picture?: string | null;
}

export interface UserRoleUpdateRequest {
  role: Role;
  reason?: string;
}

export interface UserStatusUpdateRequest {
  is_active: boolean;
  reason?: string;
}

export interface UserActivity {
  user_id: string;
  ideas_submitted_count: number;
  comments_count: number;
  reviews_count: number;
  active_sessions_count: number;
  last_login_at: string | null;
}

export interface UserListFilters {
  page?: number;
  page_size?: number;
  role?: Role | "";
  is_active?: boolean | "";
  search?: string;
}

export interface AuditLogEntry {
  id: string;
  actor_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  before_state: Record<string, unknown> | null;
  after_state: Record<string, unknown> | null;
  metadata_info: Record<string, unknown> | null;
  ip_address: string | null;
  request_id: string | null;
  created_at: string;
}

export interface AppConfigItem {
  id: string;
  key: string;
  value: Record<string, unknown>;
  description: string | null;
  updated_by: string | null;
  updated_at: string;
}

export interface AIConfigUpdateRequest {
  ai_enabled?: boolean;
  active_provider?: string;
  base_url?: string;
  evaluation_model?: string;
  embedding_model?: string;
  similarity_high_threshold?: number;
  similarity_medium_threshold?: number;
  weights?: Record<string, number>;
  auto_ai_on_submit?: boolean;
}
