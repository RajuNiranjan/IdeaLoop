"use client";

import { useQuery } from "@tanstack/react-query";

import { dashboardService } from "@/services/dashboard.service";

export const DASHBOARD_QUERY_KEYS = {
  overview: ["dashboard", "overview"] as const,
  departments: ["dashboard", "departments"] as const,
  statuses: ["dashboard", "statuses"] as const,
  impact: ["dashboard", "impact"] as const,
};

export function useDashboardOverview() {
  return useQuery({
    queryKey: DASHBOARD_QUERY_KEYS.overview,
    queryFn: () => dashboardService.getOverview(),
  });
}

export function useDepartmentStats() {
  return useQuery({
    queryKey: DASHBOARD_QUERY_KEYS.departments,
    queryFn: () => dashboardService.getDepartmentStats(),
  });
}

export function useStatusStats() {
  return useQuery({
    queryKey: DASHBOARD_QUERY_KEYS.statuses,
    queryFn: () => dashboardService.getStatusStats(),
  });
}

export function useImpactDashboard() {
  return useQuery({
    queryKey: DASHBOARD_QUERY_KEYS.impact,
    queryFn: () => dashboardService.getImpactStats(),
  });
}
