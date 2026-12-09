"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { ErrorState } from "@/components/common/error-state";
import { PageLoadingSkeleton } from "@/components/common/loading-skeleton";
import { PageHeader } from "@/components/common/page-header";
import { EvaluationPanel } from "@/components/evaluations/evaluation-panel";
import { Button } from "@/components/ui/button";
import { useIdea } from "@/hooks/use-ideas";

export default function IdeaEvaluationDetailPage() {
  const params = useParams<{ id: string }>();
  const ideaId = params.id;
  const ideaQuery = useIdea(ideaId);

  if (ideaQuery.isLoading) return <PageLoadingSkeleton />;
  if (ideaQuery.isError || !ideaQuery.data) {
    return (
      <ErrorState
        title="Failed to load idea evaluation"
        error={ideaQuery.error}
        onRetry={() => ideaQuery.refetch()}
      />
    );
  }

  const idea = ideaQuery.data;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`AI Evaluation: ${idea.idea_code}`}
        description={idea.title}
        breadcrumbs={[
          { label: "Evaluations", href: "/evaluations" },
          { label: idea.idea_code, href: `/ideas/${idea.id}` },
          { label: "Evaluation" },
        ]}
        actions={
          <Button variant="outline" size="sm" asChild>
            <Link href={`/ideas/${idea.id}`}>
              <ArrowLeft className="h-4 w-4" /> Back to Idea
            </Link>
          </Button>
        }
      />
      <EvaluationPanel idea={idea} />
    </div>
  );
}
