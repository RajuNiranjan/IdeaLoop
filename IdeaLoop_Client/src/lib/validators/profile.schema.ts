import { z } from "zod";

const isSafeHttpUrl = (val: string) => {
  if (!val) return true;
  try {
    const parsed = new URL(val);
    return parsed.protocol === "https:" || parsed.protocol === "http:";
  } catch {
    return false;
  }
};

export const profileFormSchema = z.object({
  full_name: z
    .string()
    .trim()
    .transform((v) => v.replace(/[\x00-\x1f\x7f]/g, ""))
    .pipe(
      z
        .string()
        .min(2, "Full name must be at least 2 characters")
        .max(200, "Full name must not exceed 200 characters")
    ),
  profile_picture: z
    .string()
    .trim()
    .max(2048, "URL is too long")
    .refine(isSafeHttpUrl, "Profile picture must be a valid http(s) URL")
    .or(z.literal(""))
    .optional(),
});

export type ProfileFormValues = z.infer<typeof profileFormSchema>;
