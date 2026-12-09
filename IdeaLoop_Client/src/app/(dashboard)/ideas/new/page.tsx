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
    const created = await createIdea.mutateAsync(values);
    router.push(`/ideas/${created.id}`);
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title="Submit New Innovation Idea"
        description="Share an idea to improve engineering productivity, operations, security, or workplace experience."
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
        onCancel={() => router.back()}
      />
    </div>
  );
}
