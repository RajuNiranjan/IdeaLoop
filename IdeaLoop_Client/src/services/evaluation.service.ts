import { api } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import type { APIResponse, PaginationQuery } from "@/types/api";
import type { IdeaEvaluation } from "@/types/evaluation";

export const evaluationService = {
  async evaluateIdea(ideaId: string): Promise<IdeaEvaluation> {
    const res = await api.post<IdeaEvaluation>(ENDPOINTS.EVALUATIONS.TRIGGER(ideaId));
    return res.data;
  },

  async getEvaluation(ideaId: string): Promise<IdeaEvaluation> {
    const res = await api.get<IdeaEvaluation>(ENDPOINTS.EVALUATIONS.LATEST(ideaId));
    return res.data;
  },

  async getEvaluationHistory(ideaId: string): Promise<IdeaEvaluation[]> {
    const res = await api.get<IdeaEvaluation[]>(ENDPOINTS.EVALUATIONS.HISTORY(ideaId));
    return res.data;
  },

  async getAllEvaluations(
    params: PaginationQuery & { idea_id?: string } = {}
  ): Promise<APIResponse<IdeaEvaluation[]>> {
    return api.get<IdeaEvaluation[]>(ENDPOINTS.EVALUATIONS.LIST_ALL, { params });
  },
};
