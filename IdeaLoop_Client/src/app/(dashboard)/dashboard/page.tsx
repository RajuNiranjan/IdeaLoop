"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, PlusCircle, Sparkles } from "lucide-react";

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
    loading: () => <Skeleton className="h-96 w-full rounded-3xl" />,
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
          <div className="flex items-center gap-2.5">
            <Button variant="outline" asChild>
              <Link href="/evaluations">
                <Sparkles className="h-4 w-4 text-primary" />
                AI Insights
              </Link>
            </Button>
            <Button variant="aura" asChild>
              <Link href="/ideas/new">
                <PlusCircle className="h-4 w-4" />
                Submit Idea
              </Link>
            </Button>
          </div>
        }
      />

      {/* AI Spotlight Banner (Helios-inspired ambient aura card) */}
      <Card variant="aura">
        <CardContent className="flex flex-col items-start justify-between gap-4 p-6 sm:flex-row sm:items-center">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1.5 rounded-full border border-primary/25 bg-primary/10 px-2.5 py-0.5 text-[11px] font-semibold text-primary">
              <Sparkles className="h-3 w-3" />
              AI Innovation Intelligence
            </div>
            <h2 className="font-display text-lg font-bold tracking-tight text-foreground sm:text-xl">
              Decisions Powered by Multi-Criteria AI Evaluation
            </h2>
            <p className="max-w-2xl text-xs text-muted-foreground sm:text-sm">
              Move beyond guesswork with automated duplicate detection, feasibility scoring, and
              real-time business impact attribution across your organization.
            </p>
          </div>
          <Button variant="default" asChild className="shrink-0">
            <Link href="/evaluations">
              Explore AI Evaluations <ArrowRight className="h-4 w-4" />
            </Link>
          </Button>
        </CardContent>
      </Card>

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
              <div className="divide-y divide-border/70">
                {recentIdeas.slice(0, 5).map((idea) => (
                  <Link
                    key={idea.id}
                    href={`/ideas/${idea.id}`}
                    className="flex items-center justify-between gap-3 rounded-2xl px-3 py-3 transition-colors hover:bg-secondary/50"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-primary">
                          {idea.idea_code}
                        </span>
                        <span className="truncate text-sm font-medium text-foreground">
                          {idea.title}
                        </span>
                      </div>
                      <p className="mt-0.5 text-xs text-muted-foreground">
                        {idea.department} · {formatRelativeTime(idea.submitted_at)}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2.5">
                      {idea.latest_overall_score !== null ? (
                        <span className="rounded-full border border-border bg-secondary/70 px-2 py-0.5 font-mono text-xs font-semibold text-foreground">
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
              <div className="divide-y divide-border/70">
                {recentNotifications.map((notif) => (
                  <div key={notif.id} className="py-3">
                    <p className="text-sm font-medium text-foreground">{notif.title}</p>
                    <p className="mt-0.5 line-clamp-2 text-xs text-muted-foreground">
                      {notif.message}
                    </p>
                    <p className="mt-1 font-mono text-[11px] text-muted-foreground">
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
