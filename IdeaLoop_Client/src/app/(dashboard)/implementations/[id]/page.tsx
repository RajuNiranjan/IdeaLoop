"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertCircle, CheckCircle2, PlusCircle, TrendingUp } from "lucide-react";
import { toast } from "sonner";

import { EmptyState } from "@/components/common/empty-state";
import { ErrorState } from "@/components/common/error-state";
import { PageLoadingSkeleton } from "@/components/common/loading-skeleton";
import { PageHeader } from "@/components/common/page-header";
import { MilestoneStatusBadge, ProjectStatusBadge } from "@/components/common/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useHasPermission } from "@/hooks/use-permissions";
import { MILESTONE_STATUS_LABELS, PROJECT_STATUS_LABELS } from "@/lib/constants";
import { PERMISSIONS } from "@/lib/permissions";
import { formatDate } from "@/lib/utils";
import {
  impactMetricFormSchema,
  milestoneFormSchema,
  type ImpactMetricFormValues,
  type MilestoneFormValues,
} from "@/lib/validators/implementation.schema";
import { getErrorMessage } from "@/services/api/error-handler";
import { impactService } from "@/services/impact.service";
import { implementationService } from "@/services/implementation.service";
import type { MilestoneStatus, ProjectStatus } from "@/types/implementation";

export default function ImplementationDetailPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;
  const queryClient = useQueryClient();

  const canManageImpl = useHasPermission(PERMISSIONS.IMPLEMENTATIONS_MANAGE);
  const canManageImpact = useHasPermission(PERMISSIONS.IMPACT_MANAGE);

  const [actualDrafts, setActualDrafts] = useState<Record<string, string>>({});

  const projectQuery = useQuery({
    queryKey: ["implementations", "detail", projectId],
    queryFn: () => implementationService.getProjectById(projectId),
  });

  const metricsQuery = useQuery({
    queryKey: ["impact", "project", projectId],
    queryFn: () => impactService.getMetrics(projectId),
  });

  const milestoneForm = useForm<MilestoneFormValues>({
    resolver: zodResolver(milestoneFormSchema),
    defaultValues: { title: "", description: "", due_date: "", sequence: 1 },
  });

  const impactForm = useForm<ImpactMetricFormValues>({
    resolver: zodResolver(impactMetricFormSchema),
    defaultValues: {
      metric_name: "",
      metric_description: "",
      unit: "hours/week",
      baseline_value: 0,
      planned_value: 10,
      actual_value: "",
      measurement_period: "Q1 2027",
    },
  });

  const updateProjectStatus = useMutation({
    mutationFn: (status: ProjectStatus) =>
      implementationService.updateProject(projectId, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["implementations"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Project status updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const createMilestone = useMutation({
    mutationFn: (values: MilestoneFormValues) =>
      implementationService.createMilestone(projectId, {
        title: values.title,
        description: values.description || null,
        due_date: values.due_date || null,
        sequence: values.sequence,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["implementations", "detail", projectId] });
      milestoneForm.reset({ title: "", description: "", due_date: "", sequence: 1 });
      toast.success("Milestone added");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const updateMilestoneStatus = useMutation({
    mutationFn: ({ id, status }: { id: string; status: MilestoneStatus }) =>
      implementationService.updateMilestone(id, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["implementations", "detail", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Milestone updated & progress recalculated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const createImpactMetric = useMutation({
    mutationFn: (values: ImpactMetricFormValues) =>
      impactService.createMetric(projectId, {
        metric_name: values.metric_name,
        metric_description: values.metric_description || null,
        unit: values.unit,
        baseline_value: values.baseline_value,
        planned_value: values.planned_value,
        actual_value:
          values.actual_value === "" || values.actual_value === undefined
            ? null
            : Number(values.actual_value),
        measurement_period: values.measurement_period,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["impact", "project", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      impactForm.reset();
      toast.success("Business impact metric recorded");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const updateActualImpact = useMutation({
    mutationFn: ({ metricId, actualValue }: { metricId: string; actualValue: number }) =>
      impactService.updateMetric(metricId, { actual_value: actualValue }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["impact", "project", projectId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Realised actual value updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  if (projectQuery.isLoading) return <PageLoadingSkeleton />;
  if (projectQuery.isError || !projectQuery.data) {
    return (
      <ErrorState
        title="Unable to load implementation project"
        error={projectQuery.error}
        onRetry={() => projectQuery.refetch()}
      />
    );
  }

  const project = projectQuery.data;
  const metrics = metricsQuery.data ?? [];
  const todayStr = new Date().toISOString().slice(0, 10);

  const chartData = metrics.map((m) => ({
    name: m.metric_name,
    Baseline: m.baseline_value,
    Planned: m.planned_value,
    Realised: m.actual_value ?? 0,
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title={project.title}
        description={project.description}
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: "Implementations", href: "/implementations" },
          { label: project.title },
        ]}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <ProjectStatusBadge status={project.status} />
            <Button variant="outline" size="sm" asChild>
              <Link href={`/ideas/${project.idea_id}`}>View Original Idea</Link>
            </Button>
          </div>
        }
      />

      {/* Project Summary */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Owner</p>
            <p className="mt-1 font-semibold">{project.owner?.full_name ?? "Assigned Owner"}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Milestone Progress</p>
            <div className="mt-2 flex items-center gap-2">
              <Progress value={project.progress_percentage} className="h-2.5" />
              <span className="text-sm font-bold">{project.progress_percentage.toFixed(0)}%</span>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Start / Target Date</p>
            <p className="mt-1 text-sm font-medium">
              {formatDate(project.start_date)} → {formatDate(project.target_completion_date)}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Project Status Control</p>
            {canManageImpl ? (
              <Select
                aria-label="Update project status"
                className="mt-1 h-8 text-xs"
                value={project.status}
                onChange={(e) => updateProjectStatus.mutate(e.target.value as ProjectStatus)}
              >
                {Object.entries(PROJECT_STATUS_LABELS).map(([k, label]) => (
                  <option key={k} value={k}>
                    {label}
                  </option>
                ))}
              </Select>
            ) : (
              <p className="mt-1 text-sm font-medium">{PROJECT_STATUS_LABELS[project.status]}</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Milestones Section */}
      <Card>
        <CardHeader>
          <CardTitle>Implementation Milestones ({project.milestones.length})</CardTitle>
          <CardDescription>
            Project progress percentage is calculated from milestone completion.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {project.milestones.length === 0 ? (
            <EmptyState
              title="No milestones defined"
              description="Add milestones to track delivery progress."
            />
          ) : (
            <div className="divide-y divide-border">
              {project.milestones.map((m) => {
                const isOverdue =
                  m.due_date !== null &&
                  m.due_date < todayStr &&
                  m.status !== "COMPLETED";
                return (
                  <div
                    key={m.id}
                    className="flex flex-col gap-3 py-3 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs text-muted-foreground">
                          #{m.sequence}
                        </span>
                        <span className="font-medium text-foreground">{m.title}</span>
                        <MilestoneStatusBadge status={m.status} />
                        {isOverdue ? (
                          <Badge variant="destructive" className="gap-1">
                            <AlertCircle className="h-3 w-3" /> Overdue
                          </Badge>
                        ) : null}
                      </div>
                      {m.description ? (
                        <p className="text-xs text-muted-foreground">{m.description}</p>
                      ) : null}
                      <p className="text-[11px] text-muted-foreground">
                        Due: {formatDate(m.due_date)}
                        {m.completed_at ? ` · Completed ${formatDate(m.completed_at)}` : ""}
                      </p>
                    </div>

                    {canManageImpl ? (
                      <div className="flex items-center gap-2">
                        <Select
                          aria-label={`Status for ${m.title}`}
                          className="h-8 w-36 text-xs"
                          value={m.status}
                          onChange={(e) =>
                            updateMilestoneStatus.mutate({
                              id: m.id,
                              status: e.target.value as MilestoneStatus,
                            })
                          }
                        >
                          {Object.entries(MILESTONE_STATUS_LABELS).map(([k, label]) => (
                            <option key={k} value={k}>
                              {label}
                            </option>
                          ))}
                        </Select>
                        {m.status !== "COMPLETED" ? (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() =>
                              updateMilestoneStatus.mutate({ id: m.id, status: "COMPLETED" })
                            }
                          >
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                            Mark Done
                          </Button>
                        ) : null}
                      </div>
                    ) : null}
                  </div>
                );
              })}
            </div>
          )}

          {canManageImpl ? (
            <form
              onSubmit={milestoneForm.handleSubmit((vals) => createMilestone.mutate(vals))}
              className="rounded-lg border border-border bg-secondary/30 p-4 space-y-3"
            >
              <h4 className="flex items-center gap-2 text-sm font-semibold">
                <PlusCircle className="h-4 w-4 text-primary" /> Add Milestone
              </h4>
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1 sm:col-span-2">
                  <Label htmlFor="m-title">Title *</Label>
                  <Input
                    id="m-title"
                    placeholder="e.g., Deploy Bot to Staging Workspace"
                    {...milestoneForm.register("title")}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="m-seq">Sequence *</Label>
                  <Input id="m-seq" type="number" min={1} {...milestoneForm.register("sequence")} />
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1 sm:col-span-2">
                  <Label htmlFor="m-desc">Description</Label>
                  <Input id="m-desc" {...milestoneForm.register("description")} />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="m-due">Due Date</Label>
                  <Input id="m-due" type="date" {...milestoneForm.register("due_date")} />
                </div>
              </div>
              <Button type="submit" size="sm" isLoading={createMilestone.isPending}>
                Add Milestone
              </Button>
            </form>
          ) : null}
        </CardContent>
      </Card>

      {/* Business Impact Metrics */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <TrendingUp className="h-4 w-4 text-primary" />
            Business Impact Metrics (Planned vs Realised)
          </CardTitle>
          <CardDescription>
            Authoritative baseline, planned targets, and realised actual values stored on the
            backend.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {metrics.length > 0 ? (
            <>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="Baseline" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Planned" fill="#2563eb" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Realised" fill="#059669" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="divide-y divide-border rounded-lg border border-border">
                {metrics.map((m) => (
                  <div
                    key={m.id}
                    className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-foreground">{m.metric_name}</span>
                        <Badge variant="outline">{m.unit}</Badge>
                        <Badge variant="secondary">{m.measurement_period}</Badge>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Baseline: <strong>{m.baseline_value}</strong> · Planned:{" "}
                        <strong>{m.planned_value}</strong> · Realised Actual:{" "}
                        <strong>
                          {m.actual_value !== null ? m.actual_value : "Pending measurement"}
                        </strong>
                      </p>
                    </div>

                    {canManageImpact ? (
                      <div className="flex items-center gap-2">
                        <Input
                          type="number"
                          step="any"
                          aria-label={`Actual value for ${m.metric_name}`}
                          placeholder="Actual value"
                          className="h-8 w-32 text-xs"
                          value={
                            actualDrafts[m.id] ??
                            (m.actual_value !== null ? String(m.actual_value) : "")
                          }
                          onChange={(e) =>
                            setActualDrafts((prev) => ({ ...prev, [m.id]: e.target.value }))
                          }
                        />
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            const raw = actualDrafts[m.id];
                            const parsed = Number(raw);
                            if (raw === undefined || raw === "" || Number.isNaN(parsed)) {
                              toast.error("Enter a valid numeric actual value");
                              return;
                            }
                            updateActualImpact.mutate({ metricId: m.id, actualValue: parsed });
                          }}
                        >
                          Update Actual
                        </Button>
                      </div>
                    ) : null}
                  </div>
                ))}
              </div>
            </>
          ) : (
            <EmptyState
              title="No business impact metrics recorded yet"
              description="Define planned target KPIs and record realised actual values as the project delivers."
            />
          )}

          {canManageImpact ? (
            <form
              onSubmit={impactForm.handleSubmit((vals) => createImpactMetric.mutate(vals))}
              className="rounded-lg border border-border bg-secondary/30 p-4 space-y-3"
            >
              <h4 className="flex items-center gap-2 text-sm font-semibold">
                <PlusCircle className="h-4 w-4 text-primary" /> Record Impact Metric
              </h4>
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1">
                  <Label htmlFor="imp-name">Metric Name *</Label>
                  <Input
                    id="imp-name"
                    placeholder="e.g., Hours saved per week"
                    {...impactForm.register("metric_name")}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="imp-unit">Unit *</Label>
                  <Input id="imp-unit" placeholder="hours/week" {...impactForm.register("unit")} />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="imp-period">Measurement Period *</Label>
                  <Input
                    id="imp-period"
                    placeholder="Q1 2027"
                    {...impactForm.register("measurement_period")}
                  />
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1">
                  <Label htmlFor="imp-base">Baseline *</Label>
                  <Input
                    id="imp-base"
                    type="number"
                    step="any"
                    {...impactForm.register("baseline_value")}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="imp-planned">Planned Target *</Label>
                  <Input
                    id="imp-planned"
                    type="number"
                    step="any"
                    {...impactForm.register("planned_value")}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="imp-actual">Realised Actual (optional)</Label>
                  <Input
                    id="imp-actual"
                    type="number"
                    step="any"
                    {...impactForm.register("actual_value")}
                  />
                </div>
              </div>
              <div className="space-y-1">
                <Label htmlFor="imp-desc">Description</Label>
                <Textarea id="imp-desc" rows={2} {...impactForm.register("metric_description")} />
              </div>
              <Button type="submit" size="sm" isLoading={createImpactMetric.isPending}>
                Save Impact Metric
              </Button>
            </form>
          ) : null}
        </CardContent>
      </Card>
    </div>
  );
}
