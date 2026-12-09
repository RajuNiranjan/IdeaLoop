import { z } from "zod";

export const oauthCallbackParamsSchema = z.object({
  error: z.string().optional(),
  error_description: z.string().optional(),
  session_id: z.string().optional(),
});
