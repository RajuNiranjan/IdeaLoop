import { z } from "zod";

export const implementationFormSchema = z
  .object({
    idea_id: z.string().uuid("Select a valid approved idea"),
    owner_id: z.string().uuid("Select a valid owner"),
    title: z
      .string()
      .trim()
      .min(5, "Project title must be at least 5 characters")
      .max(255, "Title must not exceed 255 characters"),
    description: z
      .string()
      .trim()
      .min(10, "Description must be at least 10 characters")
      .max(5000, "Description must not exceed 5000 characters"),
    start_date: z.string().optional(),
    target_completion_date: z.string().optional(),
  })
  .superRefine((data, ctx) => {
    if (
      data.start_date &&
      data.target_completion_date &&
      data.target_completion_date < data.start_date
    ) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["target_completion_date"],
        message: "Target completion date cannot be earlier than start date.",
      });
    }
  });

export type ImplementationFormValues = z.infer<typeof implementationFormSchema>;

export const milestoneFormSchema = z.object({
  title: z
    .string()
    .trim()
    .min(3, "Milestone title must be at least 3 characters")
    .max(255, "Title must not exceed 255 characters"),
  description: z.string().trim().max(3000, "Description is too long").optional(),
  due_date: z.string().optional(),
  sequence: z.coerce.number().int().min(1, "Sequence must be at least 1").max(1000),
});

export type MilestoneFormValues = z.infer<typeof milestoneFormSchema>;

export const impactMetricFormSchema = z.object({
  metric_name: z
    .string()
    .trim()
    .min(2, "Metric name is required")
    .max(200, "Metric name is too long"),
  metric_description: z.string().trim().max(2000).optional(),
  unit: z.string().trim().min(1, "Unit is required").max(64),
  baseline_value: z.coerce.number().finite("Must be a valid number"),
  planned_value: z.coerce.number().finite("Must be a valid number"),
  actual_value: z
    .union([z.coerce.number().finite("Must be a valid number"), z.literal("")])
    .optional(),
  measurement_period: z
    .string()
    .trim()
    .min(2, "Measurement period is required")
    .max(100),
});

export type ImpactMetricFormValues = z.infer<typeof impactMetricFormSchema>;
