"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import { AlertCircle, CheckCircle2, HelpCircle, Sparkles, XCircle } from "lucide-react";
import { toast } from "sonner";

import { EmptyState } from "@/components/common/empty-state";
import { ErrorState } from "@/components/common/error-state";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { useCurrentUser } from "@/hooks/use-current-user";
import { IDEA_QUERY_KEYS } from "@/hooks/use-ideas";
import { formatDateTime } from "@/lib/utils";
import { getErrorMessage } from "@/services/api/error-handler";
import { evaluationService } from "@/services/evaluation.service";
import type { Idea } from "@/types/idea";

interface EvaluationPanelProps {
  idea: Idea;
}

export function EvaluationPanel({ idea }: EvaluationPanelProps) {
  const { user, role } = useCurrentUser();
  const queryClient = useQueryClient();

  const canEvaluate =
    role === "ADMIN" || role === "SUPERADMIN" || idea.submitted_by === user?.id;

  const historyQuery = useQuery({
    queryKey: ["evaluations", "idea", idea.id],
    queryFn: () => evaluationService.getEvaluationHistory(idea.id),
  });

  const evaluateMutation = useMutation({
    mutationFn: () => evaluationService.evaluateIdea(idea.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["evaluations", "idea", idea.id] });
      queryClient.invalidateQueries({ queryKey: IDEA_QUERY_KEYS.detail(idea.id) });
      queryClient.invalidateQueries({ queryKey: IDEA_QUERY_KEYS.all });
      toast.success("AI evaluation completed");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  if (historyQuery.isLoading) {
    return <Skeleton className="h-72 w-full rounded-xl" />;
  }

  if (historyQuery.isError) {
    return (
      <ErrorState
        title="Failed to load evaluations"
        error={historyQuery.error}
        onRetry={() => historyQuery.refetch()}
      />
    );
  }

  const evaluations = historyQuery.data ?? [];
  const latest = evaluations[0];

  if (!latest) {
    return (
      <EmptyState
        icon={<Sparkles className="h-5 w-5 text-primary" />}
        title="No AI evaluation yet"
        description="Run the AI evaluation engine to assess feasibility, business impact, cost/effort, and strategic alignment."
        action={
          canEvaluate ? (
            <Button
              onClick={() => evaluateMutation.mutate()}
              isLoading={evaluateMutation.isPending}
            >
              <Sparkles className="h-4 w-4" />
              Evaluate Idea with AI
            </Button>
          ) : undefined
        }
      />
    );
  }

  const radarData = [
    { criterion: "Feasibility", score: latest.feasibility_score },
    { criterion: "Business Impact", score: latest.business_impact_score },
    { criterion: "Cost & Effort", score: latest.cost_effort_score },
    { criterion: "Strategic Alignment", score: latest.strategic_alignment_score },
    { criterion: "Innovation", score: (latest as unknown as { innovation_score?: number | null }).innovation_score ?? 0 },
  ];

  const criteriaRows = [
    {
      label: "Feasibility",
      score: latest.feasibility_score,
      rationale: latest.feasibility_rationale,
      weight: latest.weights_used.feasibility,
    },
    {
      label: "Business Impact",
      score: latest.business_impact_score,
      rationale: latest.business_impact_rationale,
      weight: latest.weights_used.business_impact,
    },
    {
      label: "Cost & Effort (Favorability)",
      score: latest.cost_effort_score,
      rationale: latest.cost_effort_rationale,
      weight: latest.weights_used.cost_effort,
    },
    {
      label: "Strategic Alignment",
      score: latest.strategic_alignment_score,
      rationale: latest.strategic_alignment_rationale,
      weight: latest.weights_used.strategic_alignment,
    },
    {
      label: "Innovation",
      score: (latest as unknown as { innovation_score?: number | null }).innovation_score ?? 0,
      rationale:
        (latest as unknown as { innovation_rationale?: string | null }).innovation_rationale ||
        "Assesses novelty and creative differentiation of the idea.",
      weight: (latest.weights_used as Record<string, number>).innovation ?? 0,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="rounded-xl border border-primary/20 bg-accent px-4 py-2">
            <span className="text-xs font-medium text-muted-foreground">Overall Score</span>
            <p className="text-2xl font-bold text-primary">
              {latest.overall_score.toFixed(1)}
              <span className="text-sm font-normal text-muted-foreground"> / 100</span>
            </p>
          </div>
          <div className="space-y-1 text-xs text-muted-foreground">
            <p>
              Model: <Badge variant="secondary">{latest.ai_model}</Badge>{" "}
              <Badge variant="outline">{latest.prompt_version}</Badge>
            </p>
            <p>Evaluated {formatDateTime(latest.created_at)}</p>
          </div>
        </div>

        {canEvaluate ? (
          <Button
            onClick={() => evaluateMutation.mutate()}
            isLoading={evaluateMutation.isPending}
          >
            <Sparkles className="h-4 w-4" />
            Re-run Evaluation
          </Button>
        ) : null}
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Criteria Radar</CardTitle>
            <CardDescription>Individual dimension scores (0–10)</CardDescription>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radarData}>
                <PolarGrid />
                <PolarAngleAxis dataKey="criterion" tick={{ fontSize: 11 }} />
                <PolarRadiusAxis domain={[0, 10]} tick={{ fontSize: 10 }} />
                <Radar
                  dataKey="score"
                  stroke="#2563eb"
                  fill="#2563eb"
                  fillOpacity={0.25}
                />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card className="lg:col-span-3">
          <CardHeader>
            <CardTitle>Weighted Criteria Breakdown</CardTitle>
            <CardDescription>
              Overall score is deterministically computed on the backend
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {criteriaRows.map((c) => (
              <div key={c.label} className="space-y-1.5">
                <div className="flex items-center justify-between text-sm">
                  <span className="font-medium text-foreground">
                    {c.label}{" "}
                    {typeof c.weight === "number" ? (
                      <span className="text-xs text-muted-foreground">
                        ({Math.round(c.weight * 100)}%)
                      </span>
                    ) : null}
                  </span>
                  <span className="font-semibold text-foreground">{c.score.toFixed(1)} / 10</span>
                </div>
                <Progress value={c.score * 10} />
                <p className="text-xs text-muted-foreground">{c.rationale}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-emerald-700">
              <CheckCircle2 className="h-4 w-4" /> Strengths
            </CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="list-disc space-y-1.5 pl-5 text-sm text-foreground">
              {latest.strengths.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-amber-700">
              <XCircle className="h-4 w-4" /> Weaknesses
            </CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="list-disc space-y-1.5 pl-5 text-sm text-foreground">
              {latest.weaknesses.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-red-700">
              <AlertCircle className="h-4 w-4" /> Identified Risks
            </CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="list-disc space-y-1.5 pl-5 text-sm text-foreground">
              {latest.risks.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sky-700">
              <HelpCircle className="h-4 w-4" /> Missing Information
            </CardTitle>
          </CardHeader>
          <CardContent>
            {latest.missing_information.length === 0 ? (
              <p className="text-sm text-muted-foreground">No major gaps identified.</p>
            ) : (
              <ul className="list-disc space-y-1.5 pl-5 text-sm text-foreground">
                {latest.missing_information.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      {evaluations.length > 1 ? (
        <Card>
          <CardHeader>
            <CardTitle>Evaluation History ({evaluations.length})</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="divide-y divide-border text-sm">
              {evaluations.map((ev) => (
                <div key={ev.id} className="flex items-center justify-between py-2.5">
                  <div>
                    <span className="font-semibold">{ev.overall_score.toFixed(1)}/100</span>
                    <span className="ml-2 text-xs text-muted-foreground">
                      ({ev.ai_model} · {ev.prompt_version})
                    </span>
                  </div>
                  <span className="text-xs text-muted-foreground">
                    {formatDateTime(ev.created_at)}
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
