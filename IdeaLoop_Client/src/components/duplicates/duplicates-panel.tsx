"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, GitMerge, Link2, RefreshCw, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { EmptyState } from "@/components/common/empty-state";
import { ErrorState } from "@/components/common/error-state";
import { IdeaStatusBadge } from "@/components/common/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { useHasPermission } from "@/hooks/use-permissions";
import { IDEA_QUERY_KEYS, useIdeas } from "@/hooks/use-ideas";
import { RELATIONSHIP_LABELS } from "@/lib/constants";
import { PERMISSIONS } from "@/lib/permissions";
import { getErrorMessage } from "@/services/api/error-handler";
import { duplicateService } from "@/services/duplicate.service";
import type { RelationshipType } from "@/types/duplicate";
import type { Idea } from "@/types/idea";

export function DuplicatesPanel({ idea }: { idea: Idea }) {
  const canManageDuplicates = useHasPermission(PERMISSIONS.DUPLICATES_MANAGE);
  const queryClient = useQueryClient();

  const [targetIdeaId, setTargetIdeaId] = useState("");
  const [relType, setRelType] = useState<RelationshipType>("RELATED");
  const [explanation, setExplanation] = useState("");
  const [mergeTargetId, setMergeTargetId] = useState<string | null>(null);
  const [mergeReason, setMergeReason] = useState("");

  const duplicatesQuery = useQuery({
    queryKey: ["duplicates", idea.id],
    queryFn: () => duplicateService.getDuplicates(idea.id, true),
  });

  const candidateIdeasQuery = useIdeas({ page: 1, page_size: 50 });

  const linkMutation = useMutation({
    mutationFn: () =>
      duplicateService.createRelationship(idea.id, {
        target_idea_id: targetIdeaId,
        relationship_type: relType,
        explanation: explanation.trim() || undefined,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["duplicates", idea.id] });
      setTargetIdeaId("");
      setExplanation("");
      toast.success("Relationship linked successfully");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const deleteRelMutation = useMutation({
    mutationFn: (relId: string) => duplicateService.deleteRelationship(idea.id, relId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["duplicates", idea.id] });
      toast.success("Relationship removed");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const mergeMutation = useMutation({
    mutationFn: () => {
      if (!mergeTargetId) throw new Error("No merge target selected");
      return duplicateService.mergeIdea(idea.id, {
        target_idea_id: mergeTargetId,
        reason: mergeReason,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["duplicates", idea.id] });
      queryClient.invalidateQueries({ queryKey: IDEA_QUERY_KEYS.detail(idea.id) });
      setMergeTargetId(null);
      setMergeReason("");
      toast.success("Idea merged while preserving original submission");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  if (duplicatesQuery.isLoading) {
    return <Skeleton className="h-64 w-full rounded-xl" />;
  }

  if (duplicatesQuery.isError) {
    return (
      <ErrorState
        title="Failed to run duplicate analysis"
        error={duplicatesQuery.error}
        onRetry={() => duplicatesQuery.refetch()}
      />
    );
  }

  const data = duplicatesQuery.data;
  const matches = data?.matches ?? [];
  const relationships = data?.existing_relationships ?? [];
  const hasHighMatch = matches.some((m) => m.classification === "POTENTIAL_DUPLICATE");
  const selectableIdeas = (candidateIdeasQuery.data?.data ?? []).filter((i) => i.id !== idea.id);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-foreground">
            Semantic Similarity & Overlap Detection
          </h3>
          <p className="text-xs text-muted-foreground">
            Powered by pgvector cosine similarity and AI overlap explanation.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => duplicatesQuery.refetch()}
          isLoading={duplicatesQuery.isFetching}
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Re-scan Overlaps
        </Button>
      </div>

      {hasHighMatch ? (
        <div
          role="alert"
          className="flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-900"
        >
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <div className="text-sm">
            <p className="font-semibold">Potential Duplicate Detected</p>
            <p className="text-xs">
              One or more existing ideas share high semantic overlap with this submission. Review
              related proposals before approving or duplicating implementation effort.
            </p>
          </div>
        </div>
      ) : null}

      {/* Semantic Matches */}
      <Card>
        <CardHeader>
          <CardTitle>Detected Semantic Matches ({matches.length})</CardTitle>
          <CardDescription>Ranked by vector cosine similarity</CardDescription>
        </CardHeader>
        <CardContent>
          {matches.length === 0 ? (
            <EmptyState
              title="No similar ideas detected"
              description="No existing active ideas exceeded the semantic overlap threshold (or OpenAI embeddings are not configured yet)."
            />
          ) : (
            <div className="space-y-4">
              {matches.map((match) => (
                <div
                  key={match.idea_id}
                  className="rounded-lg border border-border p-4 space-y-2.5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Link
                        href={`/ideas/${match.idea_id}`}
                        className="font-mono text-xs font-semibold text-primary hover:underline"
                      >
                        {match.idea_code}
                      </Link>
                      <Link
                        href={`/ideas/${match.idea_id}`}
                        className="text-sm font-semibold text-foreground hover:text-primary"
                      >
                        {match.title}
                      </Link>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge
                        variant={
                          match.classification === "POTENTIAL_DUPLICATE" ? "warning" : "info"
                        }
                      >
                        {match.classification.replace("_", " ")}
                      </Badge>
                      <IdeaStatusBadge status={match.status} />
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <Progress value={Math.round(match.similarity_score * 100)} className="h-2 max-w-xs" />
                    <span className="text-xs font-semibold text-foreground">
                      {(match.similarity_score * 100).toFixed(1)}% match
                    </span>
                    <span className="text-xs text-muted-foreground">{match.department}</span>
                  </div>
                  {match.overlap_explanation ? (
                    <p className="text-xs text-muted-foreground">{match.overlap_explanation}</p>
                  ) : null}
                  {canManageDuplicates ? (
                    <div className="flex items-center gap-2 pt-1">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => setMergeTargetId(match.idea_id)}
                      >
                        <GitMerge className="h-3.5 w-3.5" />
                        Merge into {match.idea_code}
                      </Button>
                    </div>
                  ) : null}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Saved Relationships */}
      <Card>
        <CardHeader>
          <CardTitle>Recorded Relationships ({relationships.length})</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {relationships.length === 0 ? (
            <p className="text-sm text-muted-foreground">No recorded relationships yet.</p>
          ) : (
            <div className="divide-y divide-border">
              {relationships.map((rel) => {
                const otherIdea =
                  rel.source_idea_id === idea.id ? rel.target_idea : rel.source_idea;
                return (
                  <div key={rel.id} className="flex items-start justify-between gap-3 py-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant="outline">
                          {RELATIONSHIP_LABELS[rel.relationship_type]}
                        </Badge>
                        {otherIdea ? (
                          <Link
                            href={`/ideas/${otherIdea.id}`}
                            className="text-sm font-medium text-primary hover:underline"
                          >
                            {otherIdea.idea_code}: {otherIdea.title}
                          </Link>
                        ) : null}
                        {rel.similarity_score !== null ? (
                          <span className="text-xs text-muted-foreground">
                            ({(rel.similarity_score * 100).toFixed(1)}%)
                          </span>
                        ) : null}
                      </div>
                      {rel.explanation ? (
                        <p className="text-xs text-muted-foreground">{rel.explanation}</p>
                      ) : null}
                    </div>
                    {canManageDuplicates ? (
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label="Remove relationship"
                        onClick={() => deleteRelMutation.mutate(rel.id)}
                      >
                        <Trash2 className="h-4 w-4 text-muted-foreground hover:text-destructive" />
                      </Button>
                    ) : null}
                  </div>
                );
              })}
            </div>
          )}

          {/* Link Idea Form */}
          <div className="rounded-lg border border-border bg-secondary/30 p-4 space-y-3">
            <h4 className="flex items-center gap-2 text-sm font-semibold">
              <Link2 className="h-4 w-4 text-primary" /> Link Related Idea
            </h4>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1">
                <Label htmlFor="target-idea">Target Idea</Label>
                <Select
                  id="target-idea"
                  value={targetIdeaId}
                  onChange={(e) => setTargetIdeaId(e.target.value)}
                >
                  <option value="">Select an idea...</option>
                  {selectableIdeas.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.idea_code} – {item.title}
                    </option>
                  ))}
                </Select>
              </div>
              <div className="space-y-1">
                <Label htmlFor="rel-type">Relationship Type</Label>
                <Select
                  id="rel-type"
                  value={relType}
                  onChange={(e) => setRelType(e.target.value as RelationshipType)}
                >
                  <option value="RELATED">Related</option>
                  <option value="OVERLAPPING">Overlapping</option>
                  {canManageDuplicates ? (
                    <option value="DUPLICATE_OF">Duplicate Of</option>
                  ) : null}
                </Select>
              </div>
            </div>
            <div className="space-y-1">
              <Label htmlFor="rel-note">Explanation (optional)</Label>
              <Input
                id="rel-note"
                value={explanation}
                onChange={(e) => setExplanation(e.target.value)}
                placeholder="Explain how these ideas relate..."
              />
            </div>
            <Button
              size="sm"
              disabled={!targetIdeaId || linkMutation.isPending}
              isLoading={linkMutation.isPending}
              onClick={() => linkMutation.mutate()}
            >
              Save Relationship
            </Button>
          </div>
        </CardContent>
      </Card>

      <ConfirmDialog
        open={mergeTargetId !== null}
        onOpenChange={(open) => {
          if (!open) {
            setMergeTargetId(null);
            setMergeReason("");
          }
        }}
        title="Merge Idea into Target Proposal"
        description="Original submissions are never deleted. Merging parks this idea and records a MERGED_INTO relationship with audit history."
        confirmLabel="Confirm Merge"
        isLoading={mergeMutation.isPending}
        onConfirm={() => {
          if (mergeReason.trim().length < 5) {
            toast.error("Please provide a merge reason (at least 5 characters).");
            return;
          }
          mergeMutation.mutate();
        }}
      />
      {mergeTargetId !== null ? (
        <div className="rounded-lg border border-border bg-card p-4 space-y-2">
          <Label htmlFor="merge-reason">Merge Justification *</Label>
          <Textarea
            id="merge-reason"
            value={mergeReason}
            onChange={(e) => setMergeReason(e.target.value)}
            placeholder="Explain why these ideas are being consolidated..."
          />
        </div>
      ) : null}
    </div>
  );
}
