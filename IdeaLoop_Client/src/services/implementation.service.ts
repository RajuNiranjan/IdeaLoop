import { api } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import type { APIResponse, PaginationQuery } from "@/types/api";
import type {
  CreateImplementationRequest,
  CreateMilestoneRequest,
  ImplementationMilestone,
  ImplementationProject,
  ProjectStatus,
  UpdateImplementationRequest,
  UpdateMilestoneRequest,
} from "@/types/implementation";

export const implementationService = {
  async getProjects(
    params: PaginationQuery & { status?: ProjectStatus | ""; owner_id?: string } = {}
  ): Promise<APIResponse<ImplementationProject[]>> {
    const cleaned: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined && v !== null && v !== "") {
        cleaned[k] = v;
      }
    }
    return api.get<ImplementationProject[]>(ENDPOINTS.IMPLEMENTATIONS.LIST, {
      params: cleaned,
    });
  },

  async getProjectById(projectId: string): Promise<ImplementationProject> {
    const res = await api.get<ImplementationProject>(ENDPOINTS.IMPLEMENTATIONS.BY_ID(projectId));
    return res.data;
  },

  async createProject(payload: CreateImplementationRequest): Promise<ImplementationProject> {
    const res = await api.post<ImplementationProject, CreateImplementationRequest>(
      ENDPOINTS.IMPLEMENTATIONS.CREATE,
      payload
    );
    return res.data;
  },

  async updateProject(
    projectId: string,
    payload: UpdateImplementationRequest
  ): Promise<ImplementationProject> {
    const res = await api.put<ImplementationProject, UpdateImplementationRequest>(
      ENDPOINTS.IMPLEMENTATIONS.BY_ID(projectId),
      payload
    );
    return res.data;
  },

  async createMilestone(
    projectId: string,
    payload: CreateMilestoneRequest
  ): Promise<ImplementationMilestone> {
    const res = await api.post<ImplementationMilestone, CreateMilestoneRequest>(
      ENDPOINTS.IMPLEMENTATIONS.MILESTONES(projectId),
      payload
    );
    return res.data;
  },

  async updateMilestone(
    milestoneId: string,
    payload: UpdateMilestoneRequest
  ): Promise<ImplementationMilestone> {
    const res = await api.put<ImplementationMilestone, UpdateMilestoneRequest>(
      ENDPOINTS.IMPLEMENTATIONS.MILESTONE_BY_ID(milestoneId),
      payload
    );
    return res.data;
  },
};
