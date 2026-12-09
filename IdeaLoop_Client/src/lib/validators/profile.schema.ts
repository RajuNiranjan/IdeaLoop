import { z } from "zod";

export const profileFormSchema = z.object({
  full_name: z
    .string()
    .trim()
    .min(2, "Full name must be at least 2 characters")
    .max(200, "Full name must not exceed 200 characters"),
  profile_picture: z
    .string()
    .trim()
    .url("Profile picture must be a valid URL")
    .max(2048, "URL is too long")
    .or(z.literal(""))
    .optional(),
});

export type ProfileFormValues = z.infer<typeof profileFormSchema>;
