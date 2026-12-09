import { api } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import type { APIResponse, PaginationQuery } from "@/types/api";
import type {
  AIConfigUpdateRequest,
  AIExecutionLogsOverview,
  AIProvidersOverview,
  AIProvidersUpdateRequest,
  AIWorkflowRunItem,
  AppConfigItem,
  AuditLogEntry,
  SSOConfigResponse,
  SSOConfigUpdateRequest,
  UserActivity,
  UserListFilters,
  UserProfile,
  UserProfileUpdateRequest,
  UserRoleUpdateRequest,
  UserStatusUpdateRequest,
} from "@/types/user";

function cleanQueryParams<T extends object>(params: T): Record<string, unknown> {
  const cleaned: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      cleaned[key] = value;
    }
  }
  return cleaned;
}

export const userService = {
  async getMyProfile(): Promise<UserProfile> {
    const res = await api.get<UserProfile>(ENDPOINTS.USERS.ME);
    return res.data;
  },

  async updateMyProfile(payload: UserProfileUpdateRequest): Promise<UserProfile> {
    const res = await api.put<UserProfile, UserProfileUpdateRequest>(ENDPOINTS.USERS.ME, payload);
    return res.data;
  },

  async getUsers(filters: UserListFilters = {}): Promise<APIResponse<UserProfile[]>> {
    return api.get<UserProfile[]>(ENDPOINTS.USERS.LIST, {
      params: cleanQueryParams(filters),
    });
  },

  async getUserById(userId: string): Promise<UserProfile> {
    const res = await api.get<UserProfile>(ENDPOINTS.USERS.BY_ID(userId));
    return res.data;
  },

  async updateUserStatus(userId: string, payload: UserStatusUpdateRequest): Promise<UserProfile> {
    const res = await api.patch<UserProfile, UserStatusUpdateRequest>(
      ENDPOINTS.USERS.STATUS(userId),
      payload
    );
    return res.data;
  },

  async updateUserRole(userId: string, payload: UserRoleUpdateRequest): Promise<UserProfile> {
    const res = await api.patch<UserProfile, UserRoleUpdateRequest>(
      ENDPOINTS.USERS.ROLE(userId),
      payload
    );
    return res.data;
  },

  async getUserActivity(userId: string): Promise<UserActivity> {
    const res = await api.get<UserActivity>(ENDPOINTS.USERS.ACTIVITY(userId));
    return res.data;
  },

  async getAuditLogs(
    params: PaginationQuery & {
      actor_id?: string;
      action?: string;
      entity_type?: string;
      entity_id?: string;
    } = {}
  ): Promise<APIResponse<AuditLogEntry[]>> {
    return api.get<AuditLogEntry[]>(ENDPOINTS.ADMIN.AUDIT_LOGS, {
      params: cleanQueryParams(params),
    });
  },

  async getConfigs(): Promise<AppConfigItem[]> {
    const res = await api.get<AppConfigItem[]>(ENDPOINTS.ADMIN.CONFIGS);
    return res.data;
  },

  async upsertConfig(
    key: string,
    payload: { value: Record<string, unknown>; description?: string }
  ): Promise<AppConfigItem> {
    const res = await api.put<AppConfigItem>(ENDPOINTS.ADMIN.CONFIG_BY_KEY(key), payload);
    return res.data;
  },

  async updateAIConfig(payload: AIConfigUpdateRequest): Promise<AppConfigItem> {
    const res = await api.put<AppConfigItem, AIConfigUpdateRequest>(
      ENDPOINTS.ADMIN.AI_CONFIG,
      payload
    );
    return res.data;
  },

  async getAIProviders(): Promise<AIProvidersOverview> {
    const res = await api.get<AIProvidersOverview>(ENDPOINTS.ADMIN.AI_PROVIDERS);
    return res.data;
  },

  async updateAIProviders(payload: AIProvidersUpdateRequest): Promise<AIProvidersOverview> {
    const res = await api.put<AIProvidersOverview, AIProvidersUpdateRequest>(
      ENDPOINTS.ADMIN.AI_PROVIDERS,
      payload
    );
    return res.data;
  },

  async getSSOConfig(): Promise<SSOConfigResponse> {
    const res = await api.get<SSOConfigResponse>(ENDPOINTS.ADMIN.SSO_CONFIG);
    return res.data;
  },

  async updateSSOConfig(payload: SSOConfigUpdateRequest): Promise<SSOConfigResponse> {
    const res = await api.put<SSOConfigResponse, SSOConfigUpdateRequest>(
      ENDPOINTS.ADMIN.SSO_CONFIG,
      payload
    );
    return res.data;
  },

  async getAIWorkflows(
    params: PaginationQuery = {}
  ): Promise<APIResponse<AIWorkflowRunItem[]>> {
    return api.get<AIWorkflowRunItem[]>(ENDPOINTS.ADMIN.AI_WORKFLOWS, {
      params: cleanQueryParams(params),
    });
  },

  async getAILogs(
    params: PaginationQuery & { provider?: string } = {}
  ): Promise<APIResponse<AIExecutionLogsOverview>> {
    return api.get<AIExecutionLogsOverview>(ENDPOINTS.ADMIN.AI_LOGS, {
      params: cleanQueryParams(params),
    });
  },
};
