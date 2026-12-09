import { api } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import type { APIResponse, PaginationQuery } from "@/types/api";
import type {
  CreateCommentRequest,
  CreateReviewRequest,
  IdeaComment,
  IdeaReview,
  IdeaStatusHistory,
  WorkflowDecisionRequest,
} from "@/types/review";

export const reviewService = {
  async getComments(
    ideaId: string,
    params: PaginationQuery = {}
  ): Promise<APIResponse<IdeaComment[]>> {
    return api.get<IdeaComment[]>(ENDPOINTS.REVIEWS.COMMENTS(ideaId), { params });
  },

  async addComment(ideaId: string, payload: CreateCommentRequest): Promise<IdeaComment> {
    const res = await api.post<IdeaComment, CreateCommentRequest>(
      ENDPOINTS.REVIEWS.COMMENTS(ideaId),
      payload
    );
    return res.data;
  },

  async deleteComment(commentId: string): Promise<{ deleted: boolean; comment_id: string }> {
    const res = await api.delete<{ deleted: boolean; comment_id: string }>(
      ENDPOINTS.REVIEWS.COMMENT_BY_ID(commentId)
    );
    return res.data;
  },

  async getReviews(ideaId: string): Promise<IdeaReview[]> {
    const res = await api.get<IdeaReview[]>(ENDPOINTS.REVIEWS.REVIEWS(ideaId));
    return res.data;
  },

  async submitReview(ideaId: string, payload: CreateReviewRequest): Promise<IdeaReview> {
    const res = await api.post<IdeaReview, CreateReviewRequest>(
      ENDPOINTS.REVIEWS.REVIEWS(ideaId),
      payload
    );
    return res.data;
  },

  async makeDecision(
    ideaId: string,
    payload: WorkflowDecisionRequest
  ): Promise<IdeaStatusHistory> {
    const res = await api.post<IdeaStatusHistory, WorkflowDecisionRequest>(
      ENDPOINTS.REVIEWS.DECISION(ideaId),
      payload
    );
    return res.data;
  },

  async getStatusHistory(ideaId: string): Promise<IdeaStatusHistory[]> {
    const res = await api.get<IdeaStatusHistory[]>(ENDPOINTS.REVIEWS.HISTORY(ideaId));
    return res.data;
  },
};
