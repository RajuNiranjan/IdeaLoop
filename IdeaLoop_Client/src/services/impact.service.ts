import { api } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import type {
  CreateImpactMetricRequest,
  ImpactMetric,
  UpdateImpactMetricRequest,
} from "@/types/implementation";

export const impactService = {
  async getMetrics(projectId: string): Promise<ImpactMetric[]> {
    const res = await api.get<ImpactMetric[]>(ENDPOINTS.IMPLEMENTATIONS.IMPACT(projectId));
    return res.data;
  },

  async createMetric(
    projectId: string,
    payload: CreateImpactMetricRequest
  ): Promise<ImpactMetric> {
    const res = await api.post<ImpactMetric, CreateImpactMetricRequest>(
      ENDPOINTS.IMPLEMENTATIONS.IMPACT(projectId),
      payload
    );
    return res.data;
  },

  async updateMetric(
    metricId: string,
    payload: UpdateImpactMetricRequest
  ): Promise<ImpactMetric> {
    const res = await api.put<ImpactMetric, UpdateImpactMetricRequest>(
      ENDPOINTS.IMPLEMENTATIONS.IMPACT_BY_ID(metricId),
      payload
    );
    return res.data;
  },
};
