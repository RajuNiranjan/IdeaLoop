"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, PlusCircle } from "lucide-react";

import { ErrorState } from "@/components/common/error-state";
import { PageLoadingSkeleton } from "@/components/common/loading-skeleton";
import { PageHeader } from "@/components/common/page-header";
import { IdeaStatusBadge } from "@/components/common/status-badge";
import { KPIGrid } from "@/components/dashboard/kpi-grid";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useCurrentUser } from "@/hooks/use-current-user";
import {
  useDashboardOverview,
  useDepartmentStats,
  useImpactDashboard,
  useStatusStats,
} from "@/hooks/use-dashboard";
import { useIdeas } from "@/hooks/use-ideas";
import { useNotifications } from "@/hooks/use-notifications";
import { formatRelativeTime } from "@/lib/utils";
import { evaluationService } from "@/services/evaluation.service";

const DashboardCharts = dynamic(
  () => import("@/components/dashboard/dashboard-charts").then((m) => m.DashboardCharts),
  {
    ssr: false,
    loading: () => <Skeleton className="h-96 w-full rounded-xl" />,
  }
);

export default function DashboardPage() {
  const { user, role } = useCurrentUser();
  const isSuperAdmin = role === "SUPERADMIN";
  const isAdmin = role === "ADMIN";

  const overviewQuery = useDashboardOverview();
  const deptQuery = useDepartmentStats();
  const statusQuery = useStatusStats();
  const impactQuery = useImpactDashboard();
  const recentIdeasQuery = useIdeas({
    page: 1,
    page_size: 10,
    own_only: !isSuperAdmin && !isAdmin,
    sort_by: "created_at",
    sort_order: "desc",
  });
  const evaluationsQuery = useQuery({
    queryKey: ["evaluations", "dashboard"],
    queryFn: () => evaluationService.getAllEvaluations({ page: 1, page_size: 50 }),
  });
  const notificationsQuery = useNotifications(1, 5, false);

  if (overviewQuery.isLoading || deptQuery.isLoading || statusQuery.isLoading) {
    return <PageLoadingSkeleton />;
  }

  if (overviewQuery.isError) {
    return (
      <ErrorState
        title="Could not load dashboard metrics"
        error={overviewQuery.error}
        onRetry={() => overviewQuery.refetch()}
      />
    );
  }

  const overview = overviewQuery.data;
  if (!overview) return null;

  const recentIdeas = recentIdeasQuery.data?.data ?? [];
  const recentNotifications = notificationsQuery.data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${user?.full_name.split(" ")[0] ?? "Innovator"}`}
        description={
          isSuperAdmin
            ? "Organization-wide innovation pipeline, AI evaluation metrics, and realised business impact."
            : isAdmin
              ? "Assigned reviews, team ideas, and implementation tracking."
              : "Track your personal submitted ideas, AI evaluations, and active innovation initiatives."
        }
        actions={
          <Button asChild>
            <Link href="/ideas/new">
              <PlusCircle className="h-4 w-4" />
              Submit Idea
            </Link>
          </Button>
        }
      />

      <KPIGrid overview={overview} impact={impactQuery.data} />

      <DashboardCharts
        statusStats={statusQuery.data ?? []}
        departmentStats={deptQuery.data ?? []}
        impactStats={impactQuery.data}
        recentIdeas={recentIdeas}
        evaluations={evaluationsQuery.data?.data ?? []}
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>
                {isSuperAdmin
                  ? "All Organization Ideas"
                  : isAdmin
                    ? "Assigned & Team Ideas"
                    : "My Submitted Ideas"}
              </CardTitle>
              <CardDescription>Latest submissions and AI scores</CardDescription>
            </div>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/ideas">
                View all <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </CardHeader>
          <CardContent>
            {recentIdeas.length === 0 ? (
              <p className="py-6 text-center text-sm text-muted-foreground">
                No ideas submitted yet.
              </p>
            ) : (
              <div className="divide-y divide-border">
                {recentIdeas.slice(0, 5).map((idea) => (
                  <Link
                    key={idea.id}
                    href={`/ideas/${idea.id}`}
                    className="flex items-center justify-between gap-3 py-3 hover:bg-secondary/30 rounded-md px-2 transition-colors"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-mono font-semibold text-primary">
                          {idea.idea_code}
                        </span>
                        <span className="truncate text-sm font-medium text-foreground">
                          {idea.title}
                        </span>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {idea.department} · {formatRelativeTime(idea.submitted_at)}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      {idea.latest_overall_score !== null ? (
                        <span className="text-xs font-semibold text-foreground">
                          {idea.latest_overall_score.toFixed(1)}
                        </span>
                      ) : null}
                      <IdeaStatusBadge status={idea.status} />
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Recent Activity</CardTitle>
              <CardDescription>Latest workflow & evaluation notifications</CardDescription>
            </div>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/notifications">
                All notifications <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </CardHeader>
          <CardContent>
            {recentNotifications.length === 0 ? (
              <p className="py-6 text-center text-sm text-muted-foreground">
                No recent notifications.
              </p>
            ) : (
              <div className="divide-y divide-border">
                {recentNotifications.map((notif) => (
                  <div key={notif.id} className="py-3">
                    <p className="text-sm font-medium text-foreground">{notif.title}</p>
                    <p className="text-xs text-muted-foreground line-clamp-2">{notif.message}</p>
                    <p className="mt-1 text-[11px] text-muted-foreground">
                      {formatRelativeTime(notif.created_at)}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
