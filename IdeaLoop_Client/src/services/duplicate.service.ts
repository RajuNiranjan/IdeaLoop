import { api } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import type {
  CreateRelationshipRequest,
  DuplicateDetectionResult,
  IdeaRelationship,
  MergeIdeaRequest,
  PreSubmitDuplicateCheckRequest,
  PreSubmitDuplicateCheckResponse,
} from "@/types/duplicate";

export const duplicateService = {
  async checkPreSubmitDuplicates(
    payload: PreSubmitDuplicateCheckRequest
  ): Promise<PreSubmitDuplicateCheckResponse> {
    const res = await api.post<
      PreSubmitDuplicateCheckResponse,
      PreSubmitDuplicateCheckRequest
    >(ENDPOINTS.DUPLICATES.CHECK_PRE_SUBMIT, payload);
    return res.data;
  },

  async getDuplicates(ideaId: string, refresh = true): Promise<DuplicateDetectionResult> {
    const res = await api.get<DuplicateDetectionResult>(ENDPOINTS.DUPLICATES.DETECT(ideaId), {
      params: { refresh },
    });
    return res.data;
  },

  async createRelationship(
    ideaId: string,
    payload: CreateRelationshipRequest
  ): Promise<IdeaRelationship> {
    const res = await api.post<IdeaRelationship, CreateRelationshipRequest>(
      ENDPOINTS.DUPLICATES.RELATIONSHIPS(ideaId),
      payload
    );
    return res.data;
  },

  async deleteRelationship(
    ideaId: string,
    relationshipId: string
  ): Promise<{ deleted: boolean; relationship_id: string }> {
    const res = await api.delete<{ deleted: boolean; relationship_id: string }>(
      ENDPOINTS.DUPLICATES.DELETE_RELATIONSHIP(ideaId, relationshipId)
    );
    return res.data;
  },

  async mergeIdea(ideaId: string, payload: MergeIdeaRequest): Promise<IdeaRelationship> {
    const res = await api.post<IdeaRelationship, MergeIdeaRequest>(
      ENDPOINTS.DUPLICATES.MERGE(ideaId),
      payload
    );
    return res.data;
  },
};
