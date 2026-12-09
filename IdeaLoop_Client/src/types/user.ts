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
  orchestration_strategy?: "fallback" | "multi_provider" | "primary_only";
}

export interface AIProviderItem {
  id: string;
  label: string;
  description: string;
  enabled: boolean;
  has_api_key: boolean;
  is_available: boolean;
  priority: number;
  model: string;
  embedding_model: string | null;
  supports_embeddings: boolean;
}

export interface AIProvidersOverview {
  ai_enabled: boolean;
  auto_ai_on_submit: boolean;
  orchestration_strategy: "fallback" | "multi_provider" | "primary_only";
  providers: AIProviderItem[];
}

export interface AIProvidersUpdateRequest {
  ai_enabled?: boolean;
  auto_ai_on_submit?: boolean;
  orchestration_strategy?: "fallback" | "multi_provider" | "primary_only";
  providers?: Record<
    string,
    {
      enabled?: boolean;
      priority?: number;
      model?: string;
      embedding_model?: string | null;
    }
  >;
}

export interface SSOProviderStatus {
  id: string;
  label: string;
  enabled: boolean;
  configured: boolean;
  available: boolean;
}

export interface SSOConfigResponse {
  google_enabled: boolean;
  microsoft_enabled: boolean;
  providers: Record<string, SSOProviderStatus>;
}

export interface SSOConfigUpdateRequest {
  google_enabled?: boolean;
  microsoft_enabled?: boolean;
}

export interface AIWorkflowRunItem {
  id: string;
  idea_id: string;
  triggered_by: string | null;
  trigger_type: string;
  status: string;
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

export interface AIExecutionLogItem {
  id: string;
  workflow_run_id: string | null;
  idea_id: string | null;
  provider: string;
  model: string;
  operation: string;
  status: string;
  latency_ms: number | null;
  tokens_used: number | null;
  error_message: string | null;
  created_at: string;
}

export interface ProviderUsageStats {
  provider: string;
  total_calls: number;
  success_calls: number;
  failed_calls: number;
  avg_latency_ms: number | null;
  total_tokens: number;
}

export interface AIExecutionLogsOverview {
  logs: AIExecutionLogItem[];
  provider_usage: ProviderUsageStats[];
}
