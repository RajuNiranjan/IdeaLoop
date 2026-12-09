"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { DEPARTMENTS } from "@/lib/constants";
import { ideaFormSchema, type IdeaFormValues } from "@/lib/validators/idea.schema";

interface IdeaFormProps {
  mode: "create" | "edit";
  defaultValues?: Partial<IdeaFormValues>;
  isSubmitting: boolean;
  onSubmit: (values: IdeaFormValues) => Promise<void> | void;
  onCancel?: () => void;
}

export function IdeaForm({
  mode,
  defaultValues,
  isSubmitting,
  onSubmit,
  onCancel,
}: IdeaFormProps) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<IdeaFormValues>({
    resolver: zodResolver(ideaFormSchema),
    defaultValues: {
      title: defaultValues?.title ?? "",
      department: defaultValues?.department ?? DEPARTMENTS[0],
      description: defaultValues?.description ?? "",
      expected_impact: defaultValues?.expected_impact ?? "",
    },
  });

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
            <Label htmlFor="title">Idea Title *</Label>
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
            <Label htmlFor="description">Detailed Description *</Label>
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

          <div className="space-y-1.5">
            <Label htmlFor="expected_impact">Expected Business Impact *</Label>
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

          <div className="flex items-center justify-end gap-3 pt-2">
            {onCancel ? (
              <Button type="button" variant="outline" onClick={onCancel} disabled={isSubmitting}>
                Cancel
              </Button>
            ) : null}
            <Button type="submit" isLoading={isSubmitting} disabled={isSubmitting}>
              {mode === "create" ? "Submit Idea" : "Save Changes"}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
