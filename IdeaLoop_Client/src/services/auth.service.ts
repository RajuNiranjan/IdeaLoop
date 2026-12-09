import { appConfig } from "@/config/app.config";
import { api, httpClient } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import { clearAccessToken, coordinateTokenRefresh, setAccessToken } from "@/services/api/interceptors";
import type { AuthUser, OAuthLoginInit, OAuthProvider, TokenResponse } from "@/types/auth";
import type { SSOConfigResponse } from "@/types/user";

export const authService = {
  async getSSOProviders(): Promise<SSOConfigResponse> {
    const res = await api.get<SSOConfigResponse>(ENDPOINTS.AUTH.PROVIDERS);
    return res.data;
  },

  getOAuthLoginUrl(provider: OAuthProvider, callbackOrigin?: string): string {
    const endpoint =
      provider === "google" ? ENDPOINTS.AUTH.GOOGLE_LOGIN : ENDPOINTS.AUTH.MICROSOFT_LOGIN;
    const origin =
      callbackOrigin || (typeof window !== "undefined" ? window.location.origin : "");
    const redirectAfter = origin ? `${origin}/auth/callback` : "";
    const params = new URLSearchParams({ redirect: "true" });
    if (redirectAfter) {
      params.set("redirect_after", redirectAfter);
    }
    return `${appConfig.apiBaseUrl}${endpoint}?${params.toString()}`;
  },

  async getOAuthLinkUrl(provider: OAuthProvider): Promise<OAuthLoginInit> {
    const endpoint =
      provider === "google" ? ENDPOINTS.AUTH.GOOGLE_LINK : ENDPOINTS.AUTH.MICROSOFT_LINK;
    const res = await api.get<OAuthLoginInit>(endpoint);
    return res.data;
  },

  async refreshSession(): Promise<TokenResponse | null> {
    const token = await coordinateTokenRefresh(httpClient);
    if (!token) {
      return null;
    }
    const me = await this.getCurrentUser();
    return {
      access_token: token,
      token_type: "Bearer",
      expires_in: 900,
      session_id: "",
      user: me,
    };
  },

  async getCurrentUser(): Promise<AuthUser> {
    const res = await api.get<AuthUser>(ENDPOINTS.AUTH.ME);
    return res.data;
  },

  setSessionAccessToken(token: string | null): void {
    setAccessToken(token);
  },

  async logout(): Promise<void> {
    try {
      await api.post<{ logged_out: boolean }>(ENDPOINTS.AUTH.LOGOUT);
    } finally {
      clearAccessToken();
    }
  },

  async logoutAll(): Promise<{ revoked_tokens: number }> {
    try {
      const res = await api.post<{ revoked_tokens: number }>(ENDPOINTS.AUTH.LOGOUT_ALL);
      return res.data;
    } finally {
      clearAccessToken();
    }
  },
};
