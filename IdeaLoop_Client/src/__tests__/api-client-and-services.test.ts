import { beforeEach, describe, expect, it, vi } from "vitest";
import axios, { AxiosHeaders } from "axios";

import { httpClient } from "@/services/api/client";
import { normalizeApiError } from "@/services/api/error-handler";
import { clearAccessToken, getAccessToken, setAccessToken } from "@/services/api/interceptors";
import { ideaService } from "@/services/idea.service";
import { authService } from "@/services/auth.service";

describe("Centralized API client and error handling", () => {
  beforeEach(() => {
    clearAccessToken();
    vi.restoreAllMocks();
  });

  it("normalizes backend validation errors consistently", () => {
    const axiosErr = new axios.AxiosError(
      "Request failed with status code 422",
      "ERR_BAD_REQUEST",
      undefined,
      undefined,
      {
        status: 422,
        statusText: "Unprocessable Entity",
        headers: new AxiosHeaders(),
        config: { headers: new AxiosHeaders() },
        data: {
          success: false,
          message: "Validation failed",
          errors: [{ field: "title", message: "Title too short" }],
          error_code: "VALIDATION_ERROR",
        },
      }
    );

    const normalized = normalizeApiError(axiosErr);
    expect(normalized.statusCode).toBe(422);
    expect(normalized.message).toBe("Validation failed");
    expect(normalized.errors[0]?.field).toBe("title");
  });

  it("generates OAuth login redirect URLs pointing to backend endpoints", () => {
    const googleUrl = authService.getOAuthLoginUrl("google", "http://localhost:3000");
    expect(googleUrl).toContain("/auth/google/login");
    expect(googleUrl).toContain("redirect_after=");

    const msUrl = authService.getOAuthLoginUrl("microsoft", "http://localhost:3000");
    expect(msUrl).toContain("/auth/microsoft/login");
  });

  it("sends Bearer access token from memory and parses APIResponse envelope", async () => {
    setAccessToken("test-jwt-token");
    const getSpy = vi.spyOn(httpClient, "get").mockResolvedValue({
      data: {
        success: true,
        message: "Ideas retrieved",
        data: [],
        meta: {
          total: 0,
          page: 1,
          page_size: 10,
          total_pages: 0,
          has_next: false,
          has_prev: false,
        },
      },
    });

    const result = await ideaService.getIdeas({ page: 1, page_size: 10 });
    expect(getAccessToken()).toBe("test-jwt-token");
    expect(getSpy).toHaveBeenCalledWith("/ideas", { params: { page: 1, page_size: 10 } });
    expect(result.success).toBe(true);
    expect(result.data).toEqual([]);
  });
});
