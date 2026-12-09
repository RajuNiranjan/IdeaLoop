import { api } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import type { APIResponse } from "@/types/api";
import type {
  Idea,
  IdeaCreateRequest,
  IdeaListFilters,
  IdeaListItem,
  IdeaUpdateRequest,
} from "@/types/idea";

function cleanFilters(filters: IdeaListFilters): Record<string, unknown> {
  const params: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null && value !== "") {
      params[key] = value;
    }
  }
  return params;
}

export const ideaService = {
  async getIdeas(filters: IdeaListFilters = {}): Promise<APIResponse<IdeaListItem[]>> {
    return api.get<IdeaListItem[]>(ENDPOINTS.IDEAS.LIST, {
      params: cleanFilters(filters),
    });
  },

  async getIdeaById(ideaId: string): Promise<Idea> {
    const res = await api.get<Idea>(ENDPOINTS.IDEAS.BY_ID(ideaId));
    return res.data;
  },

  async createIdea(payload: IdeaCreateRequest): Promise<Idea> {
    const res = await api.post<Idea, IdeaCreateRequest>(ENDPOINTS.IDEAS.CREATE, payload);
    return res.data;
  },

  async submitDraft(ideaId: string): Promise<Idea> {
    const res = await api.post<Idea>(ENDPOINTS.IDEAS.SUBMIT(ideaId));
    return res.data;
  },

  async updateIdea(ideaId: string, payload: IdeaUpdateRequest): Promise<Idea> {
    const res = await api.put<Idea, IdeaUpdateRequest>(ENDPOINTS.IDEAS.BY_ID(ideaId), payload);
    return res.data;
  },

  async deleteIdea(ideaId: string): Promise<{ deleted: boolean; idea_id: string }> {
    const res = await api.delete<{ deleted: boolean; idea_id: string }>(
      ENDPOINTS.IDEAS.BY_ID(ideaId)
    );
    return res.data;
  },

  async assignReviewer(ideaId: string, reviewerId: string): Promise<Idea> {
    const res = await api.post<Idea, { reviewer_id: string }>(
      ENDPOINTS.IDEAS.ASSIGN_REVIEWER(ideaId),
      { reviewer_id: reviewerId }
    );
    return res.data;
  },
};
