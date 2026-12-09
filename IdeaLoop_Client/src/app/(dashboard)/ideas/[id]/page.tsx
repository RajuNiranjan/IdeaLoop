"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Lock, Pencil, RefreshCw, Rocket, Send, Sparkles, Trash2 } from "lucide-react";

import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { ErrorState } from "@/components/common/error-state";
import { PageLoadingSkeleton } from "@/components/common/loading-skeleton";
import { PageHeader } from "@/components/common/page-header";
import { IdeaStatusBadge } from "@/components/common/status-badge";
import { DuplicatesPanel } from "@/components/duplicates/duplicates-panel";
import { EvaluationPanel } from "@/components/evaluations/evaluation-panel";
import { SuggestionsPanel } from "@/components/ideas/suggestions-panel";
import { DiscussionAndWorkflowPanel } from "@/components/reviews/discussion-and-workflow-panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useCurrentUser } from "@/hooks/use-current-user";
import { useDeleteIdea, useIdea, useSubmitDraft } from "@/hooks/use-ideas";
import { useHasPermission } from "@/hooks/use-permissions";
import { USER_EDITABLE_STATUSES } from "@/lib/constants";
import { PERMISSIONS } from "@/lib/permissions";
import { formatDateTime } from "@/lib/utils";
import { implementationService } from "@/services/implementation.service";

export default function IdeaDetailPage() {
  const params = useParams<{ id: string }>();
  const ideaId = params.id;
  const router = useRouter();
  const { user, role } = useCurrentUser();
  const isAdmin = role === "ADMIN" || role === "SUPERADMIN";
  const canCreateImpl = useHasPermission(PERMISSIONS.IMPLEMENTATIONS_MANAGE);

  const [confirmDeleteOpen, setConfirmDeleteOpen] = useState(false);
  const [confirmSubmitOpen, setConfirmSubmitOpen] = useState(false);

  const ideaQuery = useIdea(ideaId);
  const deleteIdea = useDeleteIdea();
  const submitDraft = useSubmitDraft();

  const implementationsQuery = useQuery({
    queryKey: ["implementations", "for-idea", ideaId],
    queryFn: () => implementationService.getProjects({ page: 1, page_size: 50 }),
    enabled: Boolean(ideaQuery.data),
  });

  if (ideaQuery.isLoading) return <PageLoadingSkeleton />;
  if (ideaQuery.isError || !ideaQuery.data) {
    return (
      <ErrorState
        title="Unable to load idea details"
        error={ideaQuery.error}
        onRetry={() => ideaQuery.refetch()}
      />
    );
  }

  const idea = ideaQuery.data;
  const isOwner = idea.submitted_by === user?.id;
  const isSuperAdmin = role === "SUPERADMIN";
  const canEdit = isOwner && USER_EDITABLE_STATUSES.has(idea.status);
  const isDeleteLockedByStatus =
    idea.status === "IN_IMPLEMENTATION" || idea.status === "COMPLETED";
  const showDeleteButton =
    isSuperAdmin || (isOwner && USER_EDITABLE_STATUSES.has(idea.status));

  const linkedProject = (implementationsQuery.data?.data ?? []).find(
    (p) => p.idea_id === idea.id
  );

  const handleDelete = async () => {
    await deleteIdea.mutateAsync(idea.id);
    setConfirmDeleteOpen(false);
    router.push(idea.status === "DRAFT" ? "/ideas/drafts" : "/ideas");
  };

  const handleSubmitDraft = async () => {
    await submitDraft.mutateAsync(idea.id);
    setConfirmSubmitOpen(false);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${idea.idea_code}: ${idea.title}`}
        description={
          idea.submitted_at
            ? `Submitted in ${idea.department} on ${formatDateTime(idea.submitted_at)}`
            : `Private draft in ${idea.department} (not yet submitted)`
        }
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          {
            label: idea.status === "DRAFT" ? "Drafts" : "Submitted Ideas",
            href: idea.status === "DRAFT" ? "/ideas/drafts" : "/ideas",
          },
          { label: idea.idea_code },
        ]}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => ideaQuery.refetch()}
              disabled={ideaQuery.isFetching}
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${ideaQuery.isFetching ? "animate-spin" : ""}`}
              />
              Refresh
            </Button>
            <IdeaStatusBadge status={idea.status} />
            {isOwner && idea.status !== "DRAFT" && !isAdmin ? (
              <Badge variant="secondary" className="gap-1">
                <Lock className="h-3 w-3" />
                Read-only
              </Badge>
            ) : null}
            {idea.latest_overall_score !== null ? (
              <Badge variant="default">AI Score: {idea.latest_overall_score.toFixed(1)}/100</Badge>
            ) : null}
            {isOwner && idea.status === "DRAFT" ? (
              <Button size="sm" onClick={() => setConfirmSubmitOpen(true)}>
                <Send className="h-3.5 w-3.5 mr-1" />
                Submit Idea
              </Button>
            ) : null}
            {linkedProject ? (
              <Button variant="outline" size="sm" asChild>
                <Link href={`/implementations/${linkedProject.id}`}>
                  <Rocket className="h-3.5 w-3.5" />
                  View Implementation
                </Link>
              </Button>
            ) : canCreateImpl && idea.status === "APPROVED" ? (
              <Button size="sm" asChild>
                <Link href={`/implementations?createFor=${idea.id}`}>
                  <Rocket className="h-3.5 w-3.5" />
                  Start Implementation
                </Link>
              </Button>
            ) : null}
            {canEdit ? (
              <Button variant="outline" size="sm" asChild>
                <Link href={`/ideas/${idea.id}/edit`}>
                  <Pencil className="h-3.5 w-3.5" />
                  Edit
                </Link>
              </Button>
            ) : null}
            {showDeleteButton ? (
              <Button
                variant="destructive"
                size="sm"
                disabled={isDeleteLockedByStatus}
                title={
                  isDeleteLockedByStatus
                    ? "Ideas in implementation or completed cannot be deleted"
                    : "Delete idea"
                }
                onClick={() => {
                  if (!isDeleteLockedByStatus) {
                    setConfirmDeleteOpen(true);
                  }
                }}
              >
                <Trash2 className="h-3.5 w-3.5" />
                Delete
              </Button>
            ) : null}
          </div>
        }
      />

      <Tabs defaultValue="overview" className="w-full">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="evaluation">AI Evaluation</TabsTrigger>
          <TabsTrigger value="duplicates">Duplicates & Overlap</TabsTrigger>
          <TabsTrigger value="suggestions">AI Suggestions</TabsTrigger>
          <TabsTrigger value="workflow">Discussion & Decisions</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Problem & Proposed Solution</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <p className="whitespace-pre-wrap text-sm leading-relaxed text-foreground">
                  {idea.description}
                </p>
                <div className="rounded-lg border border-border bg-secondary/40 p-4">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    Expected Business Impact
                  </h4>
                  <p className="mt-1.5 whitespace-pre-wrap text-sm text-foreground">
                    {idea.expected_impact}
                  </p>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Metadata</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div>
                  <span className="text-xs text-muted-foreground">Idea Code</span>
                  <p className="font-mono font-semibold">{idea.idea_code}</p>
                </div>
                <div>
                  <span className="text-xs text-muted-foreground">Department</span>
                  <p className="font-medium">{idea.department}</p>
                </div>
                <div>
                  <span className="text-xs text-muted-foreground">Submitted By</span>
                  <p className="font-medium">{idea.submitter?.full_name ?? "Employee"}</p>
                  <p className="text-xs text-muted-foreground">{idea.submitter?.email}</p>
                </div>
                <div>
                  <span className="text-xs text-muted-foreground">Assigned Reviewer</span>
                  <p className="font-medium">
                    {idea.assigned_reviewer?.full_name ?? "Unassigned"}
                  </p>
                </div>
                <div>
                  <span className="text-xs text-muted-foreground">Last Updated</span>
                  <p className="text-xs">{formatDateTime(idea.updated_at)}</p>
                </div>
                {idea.latest_workflow_run ? (
                  <div className="rounded-lg border border-border bg-secondary/40 p-3 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="inline-flex items-center gap-1 text-xs font-semibold">
                        <Sparkles className="h-3.5 w-3.5 text-primary" />
                        AI Processing
                      </span>
                      <Badge
                        variant={
                          idea.latest_workflow_run.status === "COMPLETED"
                            ? "success"
                            : idea.latest_workflow_run.status === "FAILED"
                              ? "destructive"
                              : "info"
                        }
                      >
                        {idea.latest_workflow_run.status}
                      </Badge>
                    </div>
                    {idea.latest_workflow_run.steps_completed.length > 0 ? (
                      <p className="text-xs text-muted-foreground">
                        Steps: {idea.latest_workflow_run.steps_completed.join(", ")}
                      </p>
                    ) : null}
                    {idea.latest_workflow_run.providers_used.length > 0 ? (
                      <p className="text-xs text-muted-foreground">
                        Providers: {idea.latest_workflow_run.providers_used.join(", ")}
                      </p>
                    ) : null}
                    {idea.latest_workflow_run.error_message ? (
                      <p className="text-xs text-destructive">
                        {idea.latest_workflow_run.error_message}
                      </p>
                    ) : null}
                  </div>
                ) : null}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="evaluation">
          <EvaluationPanel idea={idea} />
        </TabsContent>

        <TabsContent value="duplicates">
          <DuplicatesPanel idea={idea} />
        </TabsContent>

        <TabsContent value="suggestions">
          <SuggestionsPanel idea={idea} />
        </TabsContent>

        <TabsContent value="workflow">
          <DiscussionAndWorkflowPanel idea={idea} />
        </TabsContent>
      </Tabs>

      <ConfirmDialog
        open={confirmDeleteOpen}
        onOpenChange={setConfirmDeleteOpen}
        title={`Delete ${idea.idea_code}?`}
        description="This action archives the idea and removes it from active listings."
        confirmLabel="Delete Idea"
        variant="destructive"
        isLoading={deleteIdea.isPending}
        onConfirm={handleDelete}
      />

      <ConfirmDialog
        open={confirmSubmitOpen}
        onOpenChange={setConfirmSubmitOpen}
        title={`Submit ${idea.idea_code}?`}
        description="Once submitted, this idea becomes read-only and cannot be edited or deleted. If automatic AI processing is enabled, the AI workflow will start in the background."
        confirmLabel="Submit Idea"
        isLoading={submitDraft.isPending}
        onConfirm={handleSubmitDraft}
      />
    </div>
  );
}
