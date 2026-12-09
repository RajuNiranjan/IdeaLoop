"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, ClipboardCheck, History, MessageSquare, Send } from "lucide-react";
import { toast } from "sonner";

import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { IdeaStatusBadge } from "@/components/common/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { IDEA_QUERY_KEYS } from "@/hooks/use-ideas";
import { useHasPermission } from "@/hooks/use-permissions";
import {
  ALLOWED_WORKFLOW_TRANSITIONS,
  IDEA_STATUS_LABELS,
  REVIEW_RECOMMENDATION_LABELS,
} from "@/lib/constants";
import { PERMISSIONS } from "@/lib/permissions";
import { formatDateTime, formatRelativeTime } from "@/lib/utils";
import {
  commentFormSchema,
  decisionFormSchema,
  reviewFormSchema,
  type CommentFormValues,
  type DecisionFormValues,
  type ReviewFormValues,
} from "@/lib/validators/review.schema";
import { getErrorMessage } from "@/services/api/error-handler";
import { reviewService } from "@/services/review.service";
import type { Idea } from "@/types/idea";

export function DiscussionAndWorkflowPanel({ idea }: { idea: Idea }) {
  const canDecide = useHasPermission(PERMISSIONS.IDEAS_APPROVE);
  const canReview = useHasPermission(PERMISSIONS.REVIEWS_MANAGE);
  const queryClient = useQueryClient();

  const [pendingDecision, setPendingDecision] = useState<DecisionFormValues | null>(null);

  const commentsQuery = useQuery({
    queryKey: ["comments", idea.id],
    queryFn: () => reviewService.getComments(idea.id, { page: 1, page_size: 50 }),
  });

  const reviewsQuery = useQuery({
    queryKey: ["reviews", idea.id],
    queryFn: () => reviewService.getReviews(idea.id),
  });

  const historyQuery = useQuery({
    queryKey: ["history", idea.id],
    queryFn: () => reviewService.getStatusHistory(idea.id),
  });

  const commentForm = useForm<CommentFormValues>({
    resolver: zodResolver(commentFormSchema),
    defaultValues: { comment: "" },
  });

  const reviewForm = useForm<ReviewFormValues>({
    resolver: zodResolver(reviewFormSchema),
    defaultValues: { recommendation: "APPROVE", feedback: "" },
  });

  const allowedNextStatuses = ALLOWED_WORKFLOW_TRANSITIONS[idea.status] ?? [];

  const decisionForm = useForm<DecisionFormValues>({
    resolver: zodResolver(decisionFormSchema),
    defaultValues: {
      new_status: allowedNextStatuses[0] ?? idea.status,
      reason: "",
    },
  });

  const addCommentMutation = useMutation({
    mutationFn: (values: CommentFormValues) => reviewService.addComment(idea.id, values),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["comments", idea.id] });
      commentForm.reset();
      toast.success("Comment posted");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const submitReviewMutation = useMutation({
    mutationFn: (values: ReviewFormValues) => reviewService.submitReview(idea.id, values),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["reviews", idea.id] });
      reviewForm.reset();
      toast.success("Formal review submitted");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const decisionMutation = useMutation({
    mutationFn: (values: DecisionFormValues) => reviewService.makeDecision(idea.id, values),
    onSuccess: (_data, vars) => {
      queryClient.invalidateQueries({ queryKey: ["history", idea.id] });
      queryClient.invalidateQueries({ queryKey: IDEA_QUERY_KEYS.detail(idea.id) });
      queryClient.invalidateQueries({ queryKey: IDEA_QUERY_KEYS.all });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      setPendingDecision(null);
      const nextValid = ALLOWED_WORKFLOW_TRANSITIONS[vars.new_status] ?? [];
      decisionForm.reset({
        new_status: nextValid[0] ?? allowedNextStatuses[0],
        reason: "",
      });
      toast.success("Workflow decision applied");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const comments = commentsQuery.data?.data ?? [];
  const reviews = reviewsQuery.data ?? [];
  const history = historyQuery.data ?? [];

  return (
    <div className="space-y-6">
      {/* Admin Decision Controls */}
      {canDecide && allowedNextStatuses.length > 0 ? (
        <Card className="border-primary/20">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-primary" />
              Administrative Workflow Decision
            </CardTitle>
            <CardDescription>
              Transition {idea.idea_code} from {IDEA_STATUS_LABELS[idea.status]} to a valid next
              stage.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form
              onSubmit={decisionForm.handleSubmit((vals) => setPendingDecision(vals))}
              className="space-y-4"
            >
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="decision-status">Target Status</Label>
                  <Select id="decision-status" {...decisionForm.register("new_status")}>
                    {allowedNextStatuses.map((statusOption) => (
                      <option key={statusOption} value={statusOption}>
                        {IDEA_STATUS_LABELS[statusOption]}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="decision-reason">Decision Reason</Label>
                  <Textarea
                    id="decision-reason"
                    rows={2}
                    placeholder="Provide justification (required for Reject / Request Revision)..."
                    {...decisionForm.register("reason")}
                  />
                  {decisionForm.formState.errors.reason ? (
                    <p className="text-xs text-destructive">
                      {decisionForm.formState.errors.reason.message}
                    </p>
                  ) : null}
                </div>
              </div>
              <Button type="submit" size="sm">
                Apply Workflow Decision
              </Button>
            </form>
          </CardContent>
        </Card>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Comments Thread */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MessageSquare className="h-4 w-4 text-primary" />
              Discussion ({comments.length})
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <form
              onSubmit={commentForm.handleSubmit((vals) => addCommentMutation.mutate(vals))}
              className="space-y-2"
            >
              <Textarea
                rows={3}
                placeholder="Share feedback, questions, or implementation suggestions..."
                {...commentForm.register("comment")}
              />
              {commentForm.formState.errors.comment ? (
                <p className="text-xs text-destructive">
                  {commentForm.formState.errors.comment.message}
                </p>
              ) : null}
              <Button
                type="submit"
                size="sm"
                isLoading={addCommentMutation.isPending}
              >
                <Send className="h-3.5 w-3.5" />
                Post Comment
              </Button>
            </form>

            <div className="divide-y divide-border">
              {comments.length === 0 ? (
                <p className="py-4 text-xs text-muted-foreground">No comments yet.</p>
              ) : (
                comments.map((c) => (
                  <div key={c.id} className="py-3 space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-foreground">
                        {c.author?.full_name ?? "User"}
                      </span>
                      <span className="text-muted-foreground">
                        {formatRelativeTime(c.created_at)}
                      </span>
                    </div>
                    <p className="text-sm text-foreground whitespace-pre-wrap">{c.comment}</p>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>

        {/* Formal Reviews */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ClipboardCheck className="h-4 w-4 text-primary" />
              Reviewer Feedback ({reviews.length})
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {canReview ? (
              <form
                onSubmit={reviewForm.handleSubmit((vals) => submitReviewMutation.mutate(vals))}
                className="space-y-3 rounded-lg border border-border bg-secondary/30 p-3.5"
              >
                <div className="space-y-1">
                  <Label htmlFor="review-rec">Recommendation</Label>
                  <Select id="review-rec" {...reviewForm.register("recommendation")}>
                    {Object.entries(REVIEW_RECOMMENDATION_LABELS).map(([k, label]) => (
                      <option key={k} value={k}>
                        {label}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="review-feedback">Review Feedback *</Label>
                  <Textarea
                    id="review-feedback"
                    rows={3}
                    placeholder="Provide structured review feedback..."
                    {...reviewForm.register("feedback")}
                  />
                  {reviewForm.formState.errors.feedback ? (
                    <p className="text-xs text-destructive">
                      {reviewForm.formState.errors.feedback.message}
                    </p>
                  ) : null}
                </div>
                <Button
                  type="submit"
                  size="sm"
                  isLoading={submitReviewMutation.isPending}
                >
                  Submit Formal Review
                </Button>
              </form>
            ) : null}

            <div className="divide-y divide-border">
              {reviews.length === 0 ? (
                <p className="py-4 text-xs text-muted-foreground">No formal reviews recorded.</p>
              ) : (
                reviews.map((rev) => (
                  <div key={rev.id} className="py-3 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-foreground">
                        {rev.reviewer?.full_name ?? "Reviewer"}
                      </span>
                      <Badge variant="outline">
                        {REVIEW_RECOMMENDATION_LABELS[rev.recommendation]}
                      </Badge>
                    </div>
                    <p className="text-sm text-foreground">{rev.feedback}</p>
                    <p className="text-[11px] text-muted-foreground">
                      {formatDateTime(rev.created_at)}
                    </p>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Status History Timeline */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <History className="h-4 w-4 text-primary" />
            Workflow Decision & Status Timeline
          </CardTitle>
        </CardHeader>
        <CardContent>
          {history.length === 0 ? (
            <p className="text-sm text-muted-foreground">No status transitions recorded.</p>
          ) : (
            <ol className="relative space-y-4 border-l border-border pl-5">
              {history.map((entry) => (
                <li key={entry.id} className="relative space-y-1">
                  <span className="absolute -left-[25px] top-1.5 h-2.5 w-2.5 rounded-full bg-primary" />
                  <div className="flex flex-wrap items-center gap-2">
                    {entry.previous_status ? (
                      <>
                        <IdeaStatusBadge status={entry.previous_status} />
                        <span className="text-xs text-muted-foreground">→</span>
                      </>
                    ) : null}
                    <IdeaStatusBadge status={entry.new_status} />
                    <span className="text-xs text-muted-foreground">
                      by {entry.changer?.full_name ?? "System"} ·{" "}
                      {formatDateTime(entry.created_at)}
                    </span>
                  </div>
                  {entry.reason ? (
                    <p className="text-xs text-muted-foreground">{entry.reason}</p>
                  ) : null}
                </li>
              ))}
            </ol>
          )}
        </CardContent>
      </Card>

      <ConfirmDialog
        open={pendingDecision !== null}
        onOpenChange={(open) => {
          if (!open) setPendingDecision(null);
        }}
        title="Confirm Workflow Decision"
        description={
          pendingDecision
            ? `Change ${idea.idea_code} status from ${IDEA_STATUS_LABELS[idea.status]} to ${IDEA_STATUS_LABELS[pendingDecision.new_status]}?`
            : ""
        }
        confirmLabel="Confirm Decision"
        isLoading={decisionMutation.isPending}
        onConfirm={() => {
          if (pendingDecision) {
            decisionMutation.mutate(pendingDecision);
          }
        }}
      />
    </div>
  );
}
