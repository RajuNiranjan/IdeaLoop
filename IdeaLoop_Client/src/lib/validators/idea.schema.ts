import { z } from "zod";

export const ideaFormSchema = z.object({
  title: z
    .string()
    .trim()
    .min(5, "Title must be at least 5 characters")
    .max(200, "Title must not exceed 200 characters"),
  department: z
    .string()
    .trim()
    .min(2, "Please select or enter a department")
    .max(120, "Department must not exceed 120 characters"),
  description: z
    .string()
    .trim()
    .min(30, "Description must be at least 30 characters to enable accurate AI evaluation")
    .max(5000, "Description must not exceed 5000 characters"),
  expected_impact: z
    .string()
    .trim()
    .min(10, "Expected impact must be at least 10 characters")
    .max(2500, "Expected impact must not exceed 2500 characters"),
});

export type IdeaFormValues = z.infer<typeof ideaFormSchema>;
