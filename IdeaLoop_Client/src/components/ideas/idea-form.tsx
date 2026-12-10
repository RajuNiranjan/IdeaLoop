"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertTriangle, CheckCircle2, Search } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { DEPARTMENTS } from "@/lib/constants";
import { ideaFormSchema, type IdeaFormValues } from "@/lib/validators/idea.schema";
import { httpClient } from "@/services/api/client";
import { getErrorMessage } from "@/services/api/error-handler";
import { duplicateService } from "@/services/duplicate.service";
import type { SimilarIdeaMatch } from "@/types/duplicate";

interface IdeaFormProps {
  mode: "create" | "edit";
  defaultValues?: Partial<IdeaFormValues>;
  isSubmitting: boolean;
  onSubmit: (values: IdeaFormValues) => Promise<void> | void;
  onSaveDraft?: (values: IdeaFormValues) => Promise<void> | void;
  onCancel?: () => void;
}

export function IdeaForm({
  mode,
  defaultValues,
  isSubmitting,
  onSubmit,
  onSaveDraft,
  onCancel,
}: IdeaFormProps) {
  const {
    register,
    handleSubmit,
    getValues,
    watch,
    formState: { errors, isDirty, isValid },
  } = useForm<IdeaFormValues>({
    resolver: zodResolver(ideaFormSchema),
    mode: "onTouched",
    reValidateMode: "onChange",
    defaultValues: {
      title: defaultValues?.title ?? "",
      department: defaultValues?.department ?? DEPARTMENTS[0],
      description: defaultValues?.description ?? "",
      expected_impact: defaultValues?.expected_impact ?? "",
    },
  });

  const titleValue = watch("title") ?? "";
  const descriptionValue = watch("description") ?? "";
  const impactValue = watch("expected_impact") ?? "";
  const isEditUnchangedOrInvalid = mode === "edit" && (!isDirty || !isValid);

  const [checkingDuplicates, setCheckingDuplicates] = useState(false);
  const [duplicateMatches, setDuplicateMatches] = useState<SimilarIdeaMatch[] | null>(null);
  const [painAreaEnabled, setPainAreaEnabled] = useState(false);

  useEffect(() => {
    httpClient
      .get<{ data: { pain_area_enabled: boolean } }>("/ideas/form-config")
      .then((res) => setPainAreaEnabled(Boolean(res.data?.data?.pain_area_enabled)))
      .catch(() => setPainAreaEnabled(false));
  }, []);

  const handleCheckDuplicates = async () => {
    const values = getValues();
    if (values.title.trim().length < 5 || values.description.trim().length < 20) {
      toast.error("Enter at least a title (5+ chars) and description (20+ chars) to check for duplicates.");
      return;
    }
    setCheckingDuplicates(true);
    try {
      const res = await duplicateService.checkPreSubmitDuplicates({
        title: values.title.trim(),
        department: values.department,
        description: values.description.trim(),
        expected_impact: values.expected_impact.trim() || undefined,
      });
      setDuplicateMatches(res.matches);
      if (res.matches.length === 0) {
        toast.success("No similar or duplicate ideas found.");
      } else {
        toast.warning(`Found ${res.matches.length} similar or overlapping idea(s).`);
      }
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setCheckingDuplicates(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          {mode === "create" ? "Idea Proposal Details" : "Update Idea Proposal"}
        </CardTitle>
        <CardDescription>
          Provide clear problem context and measurable expected outcomes for AI evaluation and
          semantic overlap checks.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <Label htmlFor="title">Idea Title *</Label>
              <span className="text-[11px] text-muted-foreground">
                {titleValue.trim().length}/200
              </span>
            </div>
            <Input
              id="title"
              placeholder="e.g., Automated QA Environment Booking Bot"
              aria-invalid={Boolean(errors.title)}
              {...register("title")}
            />
            {errors.title ? (
              <p className="text-xs text-destructive" role="alert">
                {errors.title.message}
              </p>
            ) : null}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="department">Department *</Label>
            <Select
              id="department"
              aria-invalid={Boolean(errors.department)}
              {...register("department")}
            >
              {DEPARTMENTS.map((dept) => (
                <option key={dept} value={dept}>
                  {dept}
                </option>
              ))}
            </Select>
            {errors.department ? (
              <p className="text-xs text-destructive" role="alert">
                {errors.department.message}
              </p>
            ) : null}
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <Label htmlFor="description">Detailed Description *</Label>
              <span className="text-[11px] text-muted-foreground">
                {descriptionValue.trim().length}/5000 (min 30)
              </span>
            </div>
            <Textarea
              id="description"
              rows={6}
              placeholder="Describe the current pain point, proposed solution, technical scope, and users impacted..."
              aria-invalid={Boolean(errors.description)}
              {...register("description")}
            />
            {errors.description ? (
              <p className="text-xs text-destructive" role="alert">
                {errors.description.message}
              </p>
            ) : (
              <p className="text-xs text-muted-foreground">Minimum 30 characters.</p>
            )}
          </div>

          {painAreaEnabled ? (
            <div className="space-y-1.5">
              <Label htmlFor="pain_area">Pain Area (Why did you get this idea?)</Label>
              <Textarea
                id="pain_area"
                rows={3}
                placeholder="e.g., Currently we have to manually coordinate in Slack and still overwrite each other's staging deployments..."
                aria-invalid={Boolean(errors.pain_area)}
                {...register("pain_area")}
              />
              {errors.pain_area ? (
                <p className="text-xs text-destructive" role="alert">
                  {errors.pain_area.message}
                </p>
              ) : (
                <p className="text-xs text-muted-foreground">
                  Describe the exact problem or friction you experienced.
                </p>
              )}
            </div>
          ) : null}

          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <Label htmlFor="expected_impact">Expected Business Impact *</Label>
              <span className="text-[11px] text-muted-foreground">
                {impactValue.trim().length}/2500 (min 10)
              </span>
            </div>
            <Textarea
              id="expected_impact"
              rows={3}
              placeholder="e.g., Save 5 engineering hours per sprint and prevent staging deployment collisions..."
              aria-invalid={Boolean(errors.expected_impact)}
              {...register("expected_impact")}
            />
            {errors.expected_impact ? (
              <p className="text-xs text-destructive" role="alert">
                {errors.expected_impact.message}
              </p>
            ) : null}
          </div>

          {mode === "create" && duplicateMatches !== null ? (
            duplicateMatches.length === 0 ? (
              <div className="flex items-center gap-2 rounded-2xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-700 dark:text-emerald-300">
                <CheckCircle2 className="h-4 w-4 shrink-0" />
                <span>No similar or overlapping ideas detected. You are good to proceed!</span>
              </div>
            ) : (
              <div
                role="alert"
                className="space-y-2.5 rounded-2xl border border-amber-500/30 bg-amber-500/10 p-4 text-amber-800 dark:text-amber-200"
              >
                <div className="flex items-center gap-2 text-xs font-semibold">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600 dark:text-amber-300" />
                  <span>
                    Found {duplicateMatches.length} similar or overlapping idea(s)
                  </span>
                </div>
                <div className="space-y-2">
                  {duplicateMatches.map((m) => (
                    <div
                      key={m.idea_id}
                      className="rounded-xl border border-amber-500/20 bg-card/80 p-3 text-xs space-y-1"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        {m.can_view === false ? (
                          <span className="font-semibold">
                            {m.idea_code}: {m.title}
                          </span>
                        ) : (
                          <Link
                            href={`/ideas/${m.idea_id}`}
                            className="font-semibold text-primary hover:underline"
                          >
                            {m.idea_code}: {m.title}
                          </Link>
                        )}
                        <div className="flex items-center gap-1.5">
                          <Badge variant={m.classification === "POTENTIAL_DUPLICATE" ? "warning" : "info"}>
                            {(m.similarity_score * 100).toFixed(0)}% match
                          </Badge>
                        </div>
                      </div>
                      {m.overlap_explanation ? (
                        <p className="text-muted-foreground">{m.overlap_explanation}</p>
                      ) : null}
                    </div>
                  ))}
                </div>
              </div>
            )
          ) : null}

          <div className="flex flex-wrap items-center justify-end gap-3 pt-2">
            {mode === "create" ? (
              <Button
                type="button"
                variant="outline"
                onClick={handleCheckDuplicates}
                isLoading={checkingDuplicates}
                disabled={isSubmitting || checkingDuplicates}
                className="mr-auto"
              >
                <Search className="h-4 w-4" />
                Check for Similar Ideas
              </Button>
            ) : null}
            {onCancel ? (
              <Button type="button" variant="outline" onClick={onCancel} disabled={isSubmitting}>
                Cancel
              </Button>
            ) : null}
            {mode === "create" && onSaveDraft ? (
              <Button
                type="button"
                variant="secondary"
                disabled={isSubmitting}
                onClick={handleSubmit(onSaveDraft)}
              >
                Save as Draft
              </Button>
            ) : null}
            <Button
              type="submit"
              isLoading={isSubmitting}
              disabled={isSubmitting || isEditUnchangedOrInvalid}
            >
              {mode === "create" ? "Submit Idea" : "Save Changes"}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
