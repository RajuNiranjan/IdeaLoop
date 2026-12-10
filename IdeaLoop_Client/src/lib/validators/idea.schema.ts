import { z } from "zod";

const stripControlChars = (val: string) => val.replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/g, "");

export const ideaFormSchema = z.object({
  title: z
    .string()
    .trim()
    .transform(stripControlChars)
    .pipe(
      z
        .string()
        .min(5, "Title must be at least 5 characters")
        .max(200, "Title must not exceed 200 characters")
    ),
  department: z
    .string()
    .trim()
    .transform(stripControlChars)
    .pipe(
      z
        .string()
        .min(2, "Please select or enter a department")
        .max(120, "Department must not exceed 120 characters")
    ),
  description: z
    .string()
    .trim()
    .transform(stripControlChars)
    .pipe(
      z
        .string()
        .min(30, "Description must be at least 30 characters to enable accurate AI evaluation")
        .max(5000, "Description must not exceed 5000 characters")
    ),
  expected_impact: z
    .string()
    .trim()
    .transform(stripControlChars)
    .pipe(
      z
        .string()
        .min(10, "Expected impact must be at least 10 characters")
        .max(2500, "Expected impact must not exceed 2500 characters")
    ),
  pain_area: z.string().trim().max(5000).optional(),
});

export type IdeaFormValues = z.infer<typeof ideaFormSchema>;
