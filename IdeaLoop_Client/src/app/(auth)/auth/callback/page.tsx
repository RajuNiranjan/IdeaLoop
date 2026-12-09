"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useDispatch } from "react-redux";
import { AlertCircle, Loader2 } from "lucide-react";

import { BrandMark } from "@/components/brand/brand-logo";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { authService } from "@/services/auth.service";
import { getErrorMessage } from "@/services/api/error-handler";
import type { AppDispatch } from "@/store";
import { clearAuthenticatedUser, setAuthenticatedUser } from "@/store/slices/auth.slice";

function CallbackHandler() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const dispatch = useDispatch<AppDispatch>();
  const [error, setError] = useState<string | null>(null);
  const processedRef = useRef(false);

  useEffect(() => {
    if (processedRef.current) return;
    processedRef.current = true;

    const oauthError = searchParams.get("error");
    if (oauthError) {
      dispatch(clearAuthenticatedUser(oauthError));
      setError(
        searchParams.get("error_description") ||
          "The identity provider declined or cancelled the login request."
      );
      return;
    }

    (async () => {
      try {
        const refreshed = await authService.refreshSession();
        if (!refreshed?.user) {
          throw new Error("Could not establish an authenticated session with the backend.");
        }
        dispatch(setAuthenticatedUser(refreshed.user));
        router.replace(refreshed.user.role === "SUPERADMIN" ? "/admin" : "/dashboard");
      } catch (err) {
        dispatch(clearAuthenticatedUser("Callback exchange failed"));
        setError(getErrorMessage(err));
      }
    })();
  }, [dispatch, router, searchParams]);

  if (error) {
    return (
      <div className="flex min-h-screen items-center justify-center px-4">
        <Card variant="aura" className="w-full max-w-md border-red-500/25">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-destructive">
              <AlertCircle className="h-5 w-5" />
              Authentication Failed
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-muted-foreground">{error}</p>
            <Button asChild className="w-full">
              <Link href="/login">Return to Sign In</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 px-4 text-center">
      <BrandMark size="lg" className="animate-pulse" />
      <div className="flex items-center gap-2 text-sm font-medium text-foreground">
        <Loader2 className="h-4 w-4 animate-spin text-primary" />
        Completing secure sign-in...
      </div>
      <p className="text-xs text-muted-foreground">
        Verifying your corporate session and loading workspace permissions.
      </p>
    </div>
  );
}

export default function OAuthCallbackPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center text-sm text-muted-foreground">
          Completing sign-in...
        </div>
      }
    >
      <CallbackHandler />
    </Suspense>
  );
}
