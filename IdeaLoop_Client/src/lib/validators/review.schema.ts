import { z } from "zod";

export const commentFormSchema = z.object({
  comment: z
    .string()
    .trim()
    .min(1, "Comment cannot be empty")
    .max(4000, "Comment must not exceed 4000 characters"),
});

export type CommentFormValues = z.infer<typeof commentFormSchema>;

export const reviewFormSchema = z.object({
  recommendation: z.enum(["APPROVE", "REQUEST_REVISION", "PARK", "REJECT", "COMMENT"]),
  feedback: z
    .string()
    .trim()
    .min(5, "Review feedback must be at least 5 characters")
    .max(5000, "Feedback must not exceed 5000 characters"),
});

export type ReviewFormValues = z.infer<typeof reviewFormSchema>;

export const decisionFormSchema = z
  .object({
    new_status: z.enum([
      "DRAFT",
      "SUBMITTED",
      "UNDER_REVIEW",
      "NEEDS_REVISION",
      "APPROVED",
      "PARKED",
      "IN_IMPLEMENTATION",
      "COMPLETED",
      "REJECTED",
    ]),
    reason: z.string().trim().max(2000, "Reason must not exceed 2000 characters").optional(),
  })
  .superRefine((data, ctx) => {
    if (
      (data.new_status === "REJECTED" || data.new_status === "NEEDS_REVISION") &&
      (!data.reason || data.reason.trim().length < 5)
    ) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["reason"],
        message: `A clear reason (at least 5 characters) is required when setting status to ${data.new_status}.`,
      });
    }
  });

export type DecisionFormValues = z.infer<typeof decisionFormSchema>;
