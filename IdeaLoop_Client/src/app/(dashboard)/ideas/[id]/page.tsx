"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Pencil, Rocket, Trash2 } from "lucide-react";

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
import { useDeleteIdea, useIdea } from "@/hooks/use-ideas";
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

  const ideaQuery = useIdea(ideaId);
  const deleteIdea = useDeleteIdea();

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
  const canEdit =
    (isAdmin && idea.status !== "COMPLETED") ||
    (isOwner && USER_EDITABLE_STATUSES.has(idea.status));
  const canDelete =
    (isAdmin && idea.status !== "IN_IMPLEMENTATION" && idea.status !== "COMPLETED") ||
    (isOwner && USER_EDITABLE_STATUSES.has(idea.status));

  const linkedProject = (implementationsQuery.data?.data ?? []).find(
    (p) => p.idea_id === idea.id
  );

  const handleDelete = async () => {
    await deleteIdea.mutateAsync(idea.id);
    setConfirmDeleteOpen(false);
    router.push("/ideas");
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${idea.idea_code}: ${idea.title}`}
        description={`Submitted in ${idea.department} on ${formatDateTime(idea.submitted_at)}`}
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: "Ideas", href: "/ideas" },
          { label: idea.idea_code },
        ]}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <IdeaStatusBadge status={idea.status} />
            {idea.latest_overall_score !== null ? (
              <Badge variant="default">AI Score: {idea.latest_overall_score.toFixed(1)}/100</Badge>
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
            {canDelete ? (
              <Button
                variant="destructive"
                size="sm"
                onClick={() => setConfirmDeleteOpen(true)}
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
    </div>
  );
}
