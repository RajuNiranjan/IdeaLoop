import { api } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import type { ImprovementSuggestion } from "@/types/evaluation";

export const suggestionService = {
  async generateSuggestions(ideaId: string): Promise<ImprovementSuggestion> {
    const res = await api.post<ImprovementSuggestion>(ENDPOINTS.SUGGESTIONS.GENERATE(ideaId));
    return res.data;
  },

  async getSuggestions(ideaId: string): Promise<ImprovementSuggestion[]> {
    const res = await api.get<ImprovementSuggestion[]>(ENDPOINTS.SUGGESTIONS.LIST(ideaId));
    return res.data;
  },
};
