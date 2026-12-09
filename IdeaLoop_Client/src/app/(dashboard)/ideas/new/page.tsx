"use client";

import { useRouter } from "next/navigation";

import { PageHeader } from "@/components/common/page-header";
import { IdeaForm } from "@/components/ideas/idea-form";
import { useCreateIdea } from "@/hooks/use-ideas";
import type { IdeaFormValues } from "@/lib/validators/idea.schema";

export default function NewIdeaPage() {
  const router = useRouter();
  const createIdea = useCreateIdea();

  const handleSubmit = async (values: IdeaFormValues) => {
    const created = await createIdea.mutateAsync({ ...values, is_draft: false });
    router.push(`/ideas/${created.id}`);
  };

  const handleSaveDraft = async (values: IdeaFormValues) => {
    await createIdea.mutateAsync({ ...values, is_draft: true });
    router.push("/ideas/drafts");
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title="Submit New Innovation Idea"
        description="Save your idea as a private draft to refine later, or submit it directly for AI processing and review."
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: "Ideas", href: "/ideas" },
          { label: "Submit Idea" },
        ]}
      />

      <IdeaForm
        mode="create"
        isSubmitting={createIdea.isPending}
        onSubmit={handleSubmit}
        onSaveDraft={handleSaveDraft}
        onCancel={() => router.back()}
      />
    </div>
  );
}
