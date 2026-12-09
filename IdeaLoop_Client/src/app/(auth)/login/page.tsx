"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, CheckCircle2, Lock, Moon, Sparkles, Sun } from "lucide-react";

import { BrandMark } from "@/components/brand/brand-logo";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { appConfig } from "@/config/app.config";
import { useAuth } from "@/hooks/use-auth";
import { useTheme } from "@/providers/theme-provider";
import { authService } from "@/services/auth.service";

const ERROR_MESSAGES: Record<string, string> = {
  session_expired: "Your session has expired. Please sign in again.",
  oauth_failed: "Single sign-on could not be completed. Please try again.",
  access_denied: "Authentication was cancelled or denied by the identity provider.",
};

function LoginContent() {
  const { user, isAuthenticated, isInitializing, loginWithGoogle, loginWithMicrosoft } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const { theme, toggleTheme } = useTheme();
  const [redirectingProvider, setRedirectingProvider] = useState<"google" | "microsoft" | null>(null);

  const ssoProvidersQuery = useQuery({
    queryKey: ["auth", "sso-providers"],
    queryFn: () => authService.getSSOProviders(),
    retry: 1,
    staleTime: 30_000,
  });

  const googleEnabled = ssoProvidersQuery.data
    ? ssoProvidersQuery.data.google_enabled && appConfig.enableGoogleLogin
    : appConfig.enableGoogleLogin;
  const microsoftEnabled = ssoProvidersQuery.data
    ? ssoProvidersQuery.data.microsoft_enabled && appConfig.enableMicrosoftLogin
    : appConfig.enableMicrosoftLogin;

  const errorKey = searchParams.get("error");
  const errorMessage = errorKey
    ? ERROR_MESSAGES[errorKey] ?? errorKey
    : null;

  useEffect(() => {
    if (!isInitializing && isAuthenticated) {
      router.replace(user?.role === "SUPERADMIN" ? "/admin" : "/dashboard");
    }
  }, [isAuthenticated, isInitializing, router, user?.role]);

  const handleGoogleLogin = () => {
    setRedirectingProvider("google");
    loginWithGoogle();
  };

  const handleMicrosoftLogin = () => {
    setRedirectingProvider("microsoft");
    loginWithMicrosoft();
  };

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden px-4 py-12">
      {/* Corner Theme Switcher */}
      <div className="absolute right-5 top-5 z-10">
        <Button
          type="button"
          variant="outline"
          size="icon"
          onClick={toggleTheme}
          aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
          className="h-9 w-9 rounded-full"
        >
          {theme === "dark" ? (
            <Sun className="h-4 w-4 text-amber-400" />
          ) : (
            <Moon className="h-4 w-4 text-primary" />
          )}
        </Button>
      </div>

      <div className="relative z-10 mx-auto w-full max-w-md space-y-7">
        <div className="flex flex-col items-center text-center">
          <BrandMark size="lg" className="mb-4 shadow-lg" />
          <div className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card/70 px-3 py-1 text-[11px] font-medium text-muted-foreground backdrop-blur-md">
            <Sparkles className="h-3 w-3 text-primary" />
            InnovateX 2026 · AI Innovation Engine
          </div>
          <h1 className="mt-3 font-display text-3xl font-bold tracking-tight text-foreground">
            {appConfig.appName}
          </h1>
          <p className="mt-1.5 text-sm text-muted-foreground">
            Enterprise AI-powered idea evaluation, duplicate intelligence, and impact tracking.
          </p>
        </div>

        <Card variant="aura" className="shadow-2xl">
          <CardHeader className="space-y-1.5 text-center">
            <CardTitle className="text-xl">Sign in to your workspace</CardTitle>
            <CardDescription>
              Use your corporate Google or Microsoft identity to submit, evaluate, and track ideas.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-5">
            {errorMessage ? (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded-2xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-600 dark:text-red-300"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{errorMessage}</span>
              </div>
            ) : null}

            <div className="space-y-3">
              {googleEnabled ? (
                <Button
                  type="button"
                  variant="outline"
                  size="lg"
                  className="w-full justify-center gap-3 font-medium"
                  disabled={redirectingProvider !== null}
                  isLoading={redirectingProvider === "google"}
                  onClick={handleGoogleLogin}
                >
                  <svg className="h-4 w-4" viewBox="0 0 24 24" aria-hidden="true">
                    <path
                      fill="#4285F4"
                      d="M23.745 12.27c0-.79-.07-1.54-.19-2.27H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-8.97Z"
                    />
                    <path
                      fill="#34A853"
                      d="M12 24c3.3 0 6.08-1.09 8.11-2.96l-3.88-3.05c-1.09.73-2.48 1.16-4.23 1.16-3.25 0-6.01-2.19-7-5.15H1.01v3.14C3.03 21.14 7.19 24 12 24Z"
                    />
                    <path
                      fill="#FBBC05"
                      d="M5 14c-.25-.73-.39-1.51-.39-2.32 0-.81.14-1.59.39-2.32V6.22H1.01C.37 7.86 0 9.72 0 11.68c0 1.96.37 3.82 1.01 5.46L5 14Z"
                    />
                    <path
                      fill="#EA4335"
                      d="M12 4.75c1.79 0 3.4.62 4.67 1.83l3.5-3.5C18.07 1.19 15.3 0 12 0 7.19 0 3.03 2.86 1.01 7.04l3.99 3.14c.99-2.96 3.75-5.43 7-5.43Z"
                    />
                  </svg>
                  Continue with Google
                </Button>
              ) : null}

              {microsoftEnabled ? (
                <Button
                  type="button"
                  variant="outline"
                  size="lg"
                  className="w-full justify-center gap-3 font-medium"
                  disabled={redirectingProvider !== null}
                  isLoading={redirectingProvider === "microsoft"}
                  onClick={handleMicrosoftLogin}
                >
                  <svg className="h-4 w-4" viewBox="0 0 21 21" aria-hidden="true">
                    <rect x="1" y="1" width="9" height="9" fill="#F25022" />
                    <rect x="11" y="1" width="9" height="9" fill="#7FBA00" />
                    <rect x="1" y="11" width="9" height="9" fill="#00A4EF" />
                    <rect x="11" y="11" width="9" height="9" fill="#FFB900" />
                  </svg>
                  Continue with Microsoft
                </Button>
              ) : null}

              {!googleEnabled && !microsoftEnabled && !ssoProvidersQuery.isLoading ? (
                <div
                  role="alert"
                  className="rounded-2xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-center text-sm text-amber-700 dark:text-amber-300"
                >
                  All SSO providers are currently disabled by your Super Admin.
                </div>
              ) : null}
            </div>

            <div className="space-y-2 rounded-2xl border border-border/70 bg-secondary/45 p-4 text-xs text-muted-foreground">
              <div className="flex items-center gap-2 font-semibold text-foreground">
                <Lock className="h-3.5 w-3.5 text-primary" />
                Enterprise Single Sign-On
              </div>
              <ul className="list-disc space-y-1 pl-5">
                <li>Passwordless OAuth 2.0 / OIDC verification</li>
                <li>HttpOnly session cookies with automatic rotation</li>
                <li>Role-based workspace permissions enforced server-side</li>
              </ul>
            </div>
          </CardContent>
        </Card>

        <div className="flex items-center justify-center gap-5 text-xs text-muted-foreground">
          <span className="inline-flex items-center gap-1.5">
            <Sparkles className="h-3.5 w-3.5 text-primary" /> AI Evaluation
          </span>
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" /> Impact Tracking
          </span>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center text-sm text-muted-foreground">
          Loading sign-in options...
        </div>
      }
    >
      <LoginContent />
    </Suspense>
  );
}
