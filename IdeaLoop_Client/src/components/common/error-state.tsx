"use client";

import { AlertTriangle, RefreshCw } from "lucide-react";

import { Button } from "@/components/ui/button";
import { getErrorMessage } from "@/services/api/error-handler";

interface ErrorStateProps {
  title?: string;
  error?: unknown;
  message?: string;
  onRetry?: () => void;
}

export function ErrorState({
  title = "Unable to load data",
  error,
  message,
  onRetry,
}: ErrorStateProps) {
  const displayMessage = message || (error ? getErrorMessage(error) : "An unexpected error occurred.");

  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center rounded-3xl border border-red-500/25 bg-red-500/5 px-6 py-12 text-center backdrop-blur-md"
    >
      <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-red-500/15 text-red-500">
        <AlertTriangle className="h-5 w-5" />
      </div>
      <h3 className="font-display text-base font-semibold text-foreground">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-muted-foreground">{displayMessage}</p>
      {onRetry ? (
        <Button variant="outline" size="sm" className="mt-5" onClick={onRetry}>
          <RefreshCw className="h-4 w-4" />
          Try again
        </Button>
      ) : null}
    </div>
  );
}
