"use client";

import { useParams, useRouter } from "next/navigation";

import { ErrorState } from "@/components/common/error-state";
import { PageLoadingSkeleton } from "@/components/common/loading-skeleton";
import { PageHeader } from "@/components/common/page-header";
import { IdeaForm } from "@/components/ideas/idea-form";
import { useCurrentUser } from "@/hooks/use-current-user";
import { useIdea, useUpdateIdea } from "@/hooks/use-ideas";
import { USER_EDITABLE_STATUSES } from "@/lib/constants";
import type { IdeaFormValues } from "@/lib/validators/idea.schema";

export default function EditIdeaPage() {
  const params = useParams<{ id: string }>();
  const ideaId = params.id;
  const router = useRouter();
  const { user, role } = useCurrentUser();

  const ideaQuery = useIdea(ideaId);
  const updateIdea = useUpdateIdea(ideaId);

  if (ideaQuery.isLoading) return <PageLoadingSkeleton />;
  if (ideaQuery.isError || !ideaQuery.data) {
    return (
      <ErrorState
        title="Failed to load idea"
        error={ideaQuery.error}
        onRetry={() => ideaQuery.refetch()}
      />
    );
  }

  const idea = ideaQuery.data;
  const isAdmin = role === "ADMIN" || role === "SUPERADMIN";
  const canEdit =
    (isAdmin && idea.status !== "COMPLETED") ||
    (idea.submitted_by === user?.id && USER_EDITABLE_STATUSES.has(idea.status));

  if (!canEdit) {
    return (
      <ErrorState
        title="Editing restricted"
        message={`Ideas in status '${idea.status}' cannot be edited with your current permissions.`}
      />
    );
  }

  const handleSubmit = async (values: IdeaFormValues) => {
    await updateIdea.mutateAsync(values);
    router.push(`/ideas/${ideaId}`);
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title={`Edit ${idea.idea_code}`}
        description={
          idea.status === "NEEDS_REVISION" && !isAdmin
            ? "Saving changes will automatically resubmit this idea for review."
            : "Update the idea details below."
        }
        breadcrumbs={[
          { label: "Ideas", href: "/ideas" },
          { label: idea.idea_code, href: `/ideas/${idea.id}` },
          { label: "Edit" },
        ]}
      />

      <IdeaForm
        mode="edit"
        defaultValues={{
          title: idea.title,
          department: idea.department,
          description: idea.description,
          expected_impact: idea.expected_impact,
        }}
        isSubmitting={updateIdea.isPending}
        onSubmit={handleSubmit}
        onCancel={() => router.push(`/ideas/${ideaId}`)}
      />
    </div>
  );
}
