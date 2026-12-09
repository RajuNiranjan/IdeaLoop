import { api } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import type {
  DashboardOverview,
  DepartmentStat,
  ImpactDashboard,
  StatusStat,
} from "@/types/dashboard";

export const dashboardService = {
  async getOverview(): Promise<DashboardOverview> {
    const res = await api.get<DashboardOverview>(ENDPOINTS.DASHBOARD.OVERVIEW);
    return res.data;
  },

  async getDepartmentStats(): Promise<DepartmentStat[]> {
    const res = await api.get<DepartmentStat[]>(ENDPOINTS.DASHBOARD.DEPARTMENT_STATS);
    return res.data;
  },

  async getStatusStats(): Promise<StatusStat[]> {
    const res = await api.get<StatusStat[]>(ENDPOINTS.DASHBOARD.STATUS_STATS);
    return res.data;
  },

  async getImpactStats(): Promise<ImpactDashboard> {
    const res = await api.get<ImpactDashboard>(ENDPOINTS.DASHBOARD.IMPACT);
    return res.data;
  },
};
