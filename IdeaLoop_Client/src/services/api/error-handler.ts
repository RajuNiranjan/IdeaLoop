import axios from "axios";

import { ApiClientError, type APIErrorPayload } from "@/types/api";

const STATUS_FALLBACK_MESSAGES: Record<number, string> = {
  400: "The request was invalid. Please review your input.",
  401: "Your session has expired. Please sign in again.",
  403: "You do not have permission to perform this action.",
  404: "The requested resource could not be found.",
  409: "A conflicting record already exists.",
  422: "Validation failed. Please check the highlighted fields.",
  429: "Too many requests. Please wait a moment and try again.",
  500: "An unexpected server error occurred. Please try again later.",
  503: "The service is temporarily unavailable.",
};

export function normalizeApiError(error: unknown): ApiClientError {
  if (error instanceof ApiClientError) {
    return error;
  }

  if (axios.isAxiosError(error)) {
    if (!error.response) {
      const isTimeout = error.code === "ECONNABORTED";
      return new ApiClientError({
        message: isTimeout
          ? "Request timed out while waiting for the server."
          : "Unable to connect to the IdeaLoop server. Please check your network connection.",
        statusCode: 0,
        errorCode: isTimeout ? "TIMEOUT" : "NETWORK_ERROR",
        isNetworkError: true,
      });
    }

    const status = error.response.status;
    const data = error.response.data as Partial<APIErrorPayload> | undefined;

    const message =
      (typeof data?.message === "string" && data.message.trim().length > 0
        ? data.message
        : STATUS_FALLBACK_MESSAGES[status]) ?? "An unexpected error occurred.";

    return new ApiClientError({
      message,
      statusCode: status,
      errorCode: data?.error_code ?? `HTTP_${status}`,
      errors: Array.isArray(data?.errors) ? data.errors : [],
      requestId: data?.request_id,
    });
  }

  if (error instanceof Error) {
    return new ApiClientError({
      message: error.message,
      statusCode: 0,
      errorCode: "UNKNOWN_ERROR",
    });
  }

  return new ApiClientError({
    message: "An unexpected error occurred.",
    statusCode: 0,
    errorCode: "UNKNOWN_ERROR",
  });
}

export function getErrorMessage(error: unknown): string {
  const normalized = normalizeApiError(error);
  if (normalized.errors.length > 0 && normalized.errors[0]?.message) {
    return `${normalized.message}: ${normalized.errors[0].message}`;
  }
  return normalized.message;
}
