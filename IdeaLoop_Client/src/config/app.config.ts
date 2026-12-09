export const appConfig = {
  appName: process.env.NEXT_PUBLIC_APP_NAME || "IdeaLoop AI",
  apiBaseUrl: process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1",
  enableGoogleLogin: process.env.NEXT_PUBLIC_ENABLE_GOOGLE_LOGIN !== "false",
  enableMicrosoftLogin: process.env.NEXT_PUBLIC_ENABLE_MICROSOFT_LOGIN !== "false",
  requestTimeoutMs: 30000,
} as const;
