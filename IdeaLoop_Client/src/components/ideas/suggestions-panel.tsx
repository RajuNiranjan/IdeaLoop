"use client";

import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Lightbulb, Pencil, Sparkles } from "lucide-react";
import { toast } from "sonner";

import { EmptyState } from "@/components/common/empty-state";
import { ErrorState } from "@/components/common/error-state";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useCurrentUser } from "@/hooks/use-current-user";
import { USER_EDITABLE_STATUSES } from "@/lib/constants";
import { formatDateTime } from "@/lib/utils";
import { getErrorMessage } from "@/services/api/error-handler";
import { suggestionService } from "@/services/suggestion.service";
import type { Idea } from "@/types/idea";

export function SuggestionsPanel({ idea }: { idea: Idea }) {
  const { user, role } = useCurrentUser();
  const queryClient = useQueryClient();

  const canGenerate =
    role === "ADMIN" || role === "SUPERADMIN" || idea.submitted_by === user?.id;
  const canEditIdea =
    (role === "ADMIN" || role === "SUPERADMIN") ||
    (idea.submitted_by === user?.id && USER_EDITABLE_STATUSES.has(idea.status));

  const suggestionsQuery = useQuery({
    queryKey: ["suggestions", idea.id],
    queryFn: () => suggestionService.getSuggestions(idea.id),
  });

  const generateMutation = useMutation({
    mutationFn: () => suggestionService.generateSuggestions(idea.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["suggestions", idea.id] });
      toast.success("AI improvement suggestions generated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  if (suggestionsQuery.isLoading) {
    return <Skeleton className="h-72 w-full rounded-xl" />;
  }

  if (suggestionsQuery.isError) {
    return (
      <ErrorState
        title="Could not load suggestions"
        error={suggestionsQuery.error}
        onRetry={() => suggestionsQuery.refetch()}
      />
    );
  }

  const list = suggestionsQuery.data ?? [];
  const latest = list[0];

  if (!latest) {
    return (
      <EmptyState
        icon={<Lightbulb className="h-5 w-5 text-primary" />}
        title="No improvement suggestions generated yet"
        description="Generate AI recommendations for MVP scoping, technical improvements, edge cases, risks, and success metrics without modifying your original submission."
        action={
          canGenerate ? (
            <Button
              onClick={() => generateMutation.mutate()}
              isLoading={generateMutation.isPending}
            >
              <Sparkles className="h-4 w-4" />
              Generate Suggestions
            </Button>
          ) : undefined
        }
      />
    );
  }

  const sections = [
    { title: "MVP Recommendations", items: latest.mvp_recommendations },
    { title: "Scope Reduction Suggestions", items: latest.scope_reduction_suggestions },
    { title: "Technical Improvements", items: latest.technical_improvements },
    { title: "Potential Risks", items: latest.potential_risks },
    { title: "Edge Cases", items: latest.edge_cases },
    { title: "Missing Requirements", items: latest.missing_requirements },
    { title: "Success Metrics", items: latest.success_metrics },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="text-xs text-muted-foreground">
          <Badge variant="secondary">{latest.ai_model}</Badge>{" "}
          <Badge variant="outline">{latest.prompt_version}</Badge>{" "}
          <span className="ml-2">Generated {formatDateTime(latest.created_at)}</span>
        </div>

        <div className="flex items-center gap-2">
          {canEditIdea ? (
            <Button variant="outline" size="sm" asChild>
              <Link href={`/ideas/${idea.id}/edit`}>
                <Pencil className="h-3.5 w-3.5" />
                Refine Idea
              </Link>
            </Button>
          ) : null}
          {canGenerate ? (
            <Button
              size="sm"
              onClick={() => generateMutation.mutate()}
              isLoading={generateMutation.isPending}
            >
              <Sparkles className="h-3.5 w-3.5" />
              Generate New Suggestions
            </Button>
          ) : null}
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Suggested Implementation Approach</CardTitle>
          <CardDescription>Phased rollout guidance (does not overwrite submission)</CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-sm leading-relaxed text-foreground">
            {latest.suggested_implementation_approach}
          </p>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        {sections.map((section) => (
          <Card key={section.title}>
            <CardHeader>
              <CardTitle>{section.title}</CardTitle>
            </CardHeader>
            <CardContent>
              {section.items.length === 0 ? (
                <p className="text-xs text-muted-foreground">None listed.</p>
              ) : (
                <ul className="list-disc space-y-1.5 pl-5 text-sm text-foreground">
                  {section.items.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
