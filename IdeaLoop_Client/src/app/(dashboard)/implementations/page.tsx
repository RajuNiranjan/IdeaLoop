"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, PlusCircle, Rocket } from "lucide-react";
import { toast } from "sonner";

import { DataTable, type DataColumn } from "@/components/common/data-table";
import { ErrorState } from "@/components/common/error-state";
import { PageHeader } from "@/components/common/page-header";
import { ProjectStatusBadge } from "@/components/common/status-badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useIdeas } from "@/hooks/use-ideas";
import { useHasPermission } from "@/hooks/use-permissions";
import { PROJECT_STATUS_LABELS } from "@/lib/constants";
import { PERMISSIONS } from "@/lib/permissions";
import { formatDate } from "@/lib/utils";
import {
  implementationFormSchema,
  type ImplementationFormValues,
} from "@/lib/validators/implementation.schema";
import { getErrorMessage } from "@/services/api/error-handler";
import { implementationService } from "@/services/implementation.service";
import { userService } from "@/services/user.service";
import type { ImplementationProject, ProjectStatus } from "@/types/implementation";

function ImplementationsPageContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const queryClient = useQueryClient();
  const canManage = useHasPermission(PERMISSIONS.IMPLEMENTATIONS_MANAGE);

  const createForIdeaId = searchParams.get("createFor");
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState<ProjectStatus | "">("");
  const [createOpen, setCreateOpen] = useState(Boolean(createForIdeaId));

  useEffect(() => {
    if (createForIdeaId) {
      setCreateOpen(true);
    }
  }, [createForIdeaId]);

  const projectsQuery = useQuery({
    queryKey: ["implementations", page, statusFilter],
    queryFn: () =>
      implementationService.getProjects({
        page,
        page_size: 15,
        status: statusFilter,
      }),
  });

  const approvedIdeasQuery = useIdeas({
    page: 1,
    page_size: 50,
    status: "APPROVED",
  });

  const usersQuery = useQuery({
    queryKey: ["users", "owners-select"],
    queryFn: () => userService.getUsers({ page: 1, page_size: 50, is_active: true }),
    enabled: canManage && createOpen,
  });

  const form = useForm<ImplementationFormValues>({
    resolver: zodResolver(implementationFormSchema),
    defaultValues: {
      idea_id: createForIdeaId ?? "",
      owner_id: "",
      title: "",
      description: "",
      start_date: "",
      target_completion_date: "",
    },
  });

  const createMutation = useMutation({
    mutationFn: (values: ImplementationFormValues) =>
      implementationService.createProject({
        idea_id: values.idea_id,
        owner_id: values.owner_id,
        title: values.title,
        description: values.description,
        start_date: values.start_date || null,
        target_completion_date: values.target_completion_date || null,
      }),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ["implementations"] });
      queryClient.invalidateQueries({ queryKey: ["ideas"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      setCreateOpen(false);
      form.reset();
      toast.success("Implementation project created");
      router.push(`/implementations/${created.id}`);
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const columns: DataColumn<ImplementationProject>[] = [
    {
      key: "title",
      header: "Project",
      render: (row) => (
        <Link
          href={`/implementations/${row.id}`}
          className="font-medium text-foreground hover:text-primary"
        >
          {row.title}
        </Link>
      ),
    },
    {
      key: "owner",
      header: "Owner",
      render: (row) => (
        <span className="text-xs text-muted-foreground">
          {row.owner?.full_name ?? "Assigned Owner"}
        </span>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (row) => <ProjectStatusBadge status={row.status} />,
    },
    {
      key: "progress",
      header: "Progress",
      render: (row) => (
        <div className="flex w-36 items-center gap-2">
          <Progress value={row.progress_percentage} className="h-2" />
          <span className="text-xs font-semibold">{row.progress_percentage.toFixed(0)}%</span>
        </div>
      ),
    },
    {
      key: "dates",
      header: "Target Completion",
      render: (row) => (
        <span className="text-xs text-muted-foreground">
          {formatDate(row.target_completion_date)}
        </span>
      ),
    },
    {
      key: "action",
      header: "",
      className: "text-right",
      render: (row) => (
        <Button variant="ghost" size="sm" asChild>
          <Link href={`/implementations/${row.id}`}>
            Manage <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Implementation Projects"
        description="Track approved ideas through delivery milestones and realised business impact."
        breadcrumbs={[{ label: "Dashboard", href: "/dashboard" }, { label: "Implementations" }]}
        actions={
          canManage ? (
            <Button onClick={() => setCreateOpen(true)}>
              <PlusCircle className="h-4 w-4" />
              New Implementation Project
            </Button>
          ) : undefined
        }
      />

      <div className="flex items-center gap-3">
        <Select
          aria-label="Filter projects by status"
          className="max-w-xs"
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value as ProjectStatus | "");
            setPage(1);
          }}
        >
          <option value="">All Project Statuses</option>
          {(Object.keys(PROJECT_STATUS_LABELS) as ProjectStatus[]).map((s) => (
            <option key={s} value={s}>
              {PROJECT_STATUS_LABELS[s]}
            </option>
          ))}
        </Select>
      </div>

      {projectsQuery.isError ? (
        <ErrorState
          title="Could not load implementation projects"
          error={projectsQuery.error}
          onRetry={() => projectsQuery.refetch()}
        />
      ) : (
        <DataTable
          columns={columns}
          rows={projectsQuery.data?.data ?? []}
          rowKey={(row) => row.id}
          isLoading={projectsQuery.isLoading}
          meta={projectsQuery.data?.meta}
          onPageChange={setPage}
          emptyTitle="No implementation projects yet"
          emptyDescription="Once an idea is approved, administrators can create an implementation project here."
          emptyAction={
            canManage ? (
              <Button onClick={() => setCreateOpen(true)}>
                <Rocket className="h-4 w-4" /> Start Project
              </Button>
            ) : undefined
          }
        />
      )}

      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent className="max-w-xl">
          <DialogHeader>
            <DialogTitle>Create Implementation Project</DialogTitle>
            <DialogDescription>
              Only APPROVED ideas are eligible to enter implementation.
            </DialogDescription>
          </DialogHeader>
          <form
            onSubmit={form.handleSubmit((vals) => createMutation.mutate(vals))}
            className="space-y-4"
          >
            <div className="space-y-1">
              <Label htmlFor="impl-idea">Approved Idea *</Label>
              <Select id="impl-idea" {...form.register("idea_id")}>
                <option value="">Select an approved idea...</option>
                {(approvedIdeasQuery.data?.data ?? []).map((idea) => (
                  <option key={idea.id} value={idea.id}>
                    {idea.idea_code} – {idea.title}
                  </option>
                ))}
              </Select>
              {form.formState.errors.idea_id ? (
                <p className="text-xs text-destructive">{form.formState.errors.idea_id.message}</p>
              ) : null}
            </div>

            <div className="space-y-1">
              <Label htmlFor="impl-owner">Project Owner *</Label>
              <Select id="impl-owner" {...form.register("owner_id")}>
                <option value="">Select project owner...</option>
                {(usersQuery.data?.data ?? []).map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.role})
                  </option>
                ))}
              </Select>
              {form.formState.errors.owner_id ? (
                <p className="text-xs text-destructive">{form.formState.errors.owner_id.message}</p>
              ) : null}
            </div>

            <div className="space-y-1">
              <Label htmlFor="impl-title">Project Title *</Label>
              <Input
                id="impl-title"
                placeholder="e.g., Q2 QA Environment Booking Bot Rollout"
                {...form.register("title")}
              />
              {form.formState.errors.title ? (
                <p className="text-xs text-destructive">{form.formState.errors.title.message}</p>
              ) : null}
            </div>

            <div className="space-y-1">
              <Label htmlFor="impl-desc">Scope & Execution Plan *</Label>
              <Textarea
                id="impl-desc"
                rows={3}
                placeholder="Outline delivery phases, dependencies, and target rollout teams..."
                {...form.register("description")}
              />
              {form.formState.errors.description ? (
                <p className="text-xs text-destructive">
                  {form.formState.errors.description.message}
                </p>
              ) : null}
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1">
                <Label htmlFor="impl-start">Start Date</Label>
                <Input id="impl-start" type="date" {...form.register("start_date")} />
              </div>
              <div className="space-y-1">
                <Label htmlFor="impl-target">Target Completion</Label>
                <Input
                  id="impl-target"
                  type="date"
                  {...form.register("target_completion_date")}
                />
                {form.formState.errors.target_completion_date ? (
                  <p className="text-xs text-destructive">
                    {form.formState.errors.target_completion_date.message}
                  </p>
                ) : null}
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" onClick={() => setCreateOpen(false)}>
                Cancel
              </Button>
              <Button type="submit" isLoading={createMutation.isPending}>
                Create Project
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default function ImplementationsPage() {
  return (
    <Suspense
      fallback={
        <div className="p-6 text-sm text-muted-foreground">
          Loading implementation projects...
        </div>
      }
    >
      <ImplementationsPageContent />
    </Suspense>
  );
}
