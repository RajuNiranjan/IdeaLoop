import type { AxiosInstance, InternalAxiosRequestConfig } from "axios";

import { ENDPOINTS } from "@/services/api/endpoints";
import { normalizeApiError } from "@/services/api/error-handler";
import type { APIResponse } from "@/types/api";
import type { TokenResponse } from "@/types/auth";

let inMemoryAccessToken: string | null = null;
let activeRefreshPromise: Promise<string | null> | null = null;
let sessionExpiredHandler: (() => void) | null = null;

interface RetryableRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export function clearAccessToken(): void {
  inMemoryAccessToken = null;
}

export function registerSessionExpiredHandler(handler: () => void): void {
  sessionExpiredHandler = handler;
}

const AUTH_SKIP_REFRESH_PATHS = [
  ENDPOINTS.AUTH.REFRESH,
  ENDPOINTS.AUTH.LOGOUT,
  ENDPOINTS.AUTH.GOOGLE_LOGIN,
  ENDPOINTS.AUTH.MICROSOFT_LOGIN,
];

function shouldSkipRefresh(url: string | undefined): boolean {
  if (!url) return false;
  return AUTH_SKIP_REFRESH_PATHS.some((path) => url.includes(path));
}

export async function coordinateTokenRefresh(
  axiosInstance: AxiosInstance
): Promise<string | null> {
  if (activeRefreshPromise) {
    return activeRefreshPromise;
  }

  activeRefreshPromise = (async () => {
    try {
      const response = await axiosInstance.post<APIResponse<TokenResponse>>(
        ENDPOINTS.AUTH.REFRESH
      );
      const newAccessToken = response.data?.data?.access_token ?? null;
      setAccessToken(newAccessToken);
      return newAccessToken;
    } catch {
      clearAccessToken();
      return null;
    } finally {
      activeRefreshPromise = null;
    }
  })();

  return activeRefreshPromise;
}

export function setupInterceptors(axiosInstance: AxiosInstance): void {
  axiosInstance.interceptors.request.use(
    (config) => {
      if (inMemoryAccessToken && !config.headers.Authorization) {
        config.headers.Authorization = `Bearer ${inMemoryAccessToken}`;
      }
      return config;
    },
    (error) => Promise.reject(normalizeApiError(error))
  );

  axiosInstance.interceptors.response.use(
    (response) => response,
    async (error) => {
      const originalRequest = error?.config as RetryableRequestConfig | undefined;
      const status = error?.response?.status as number | undefined;

      if (
        status === 401 &&
        originalRequest &&
        !originalRequest._retry &&
        !shouldSkipRefresh(originalRequest.url)
      ) {
        originalRequest._retry = true;
        const refreshedToken = await coordinateTokenRefresh(axiosInstance);
        if (refreshedToken) {
          originalRequest.headers.Authorization = `Bearer ${refreshedToken}`;
          return axiosInstance(originalRequest);
        }
        sessionExpiredHandler?.();
      }

      return Promise.reject(normalizeApiError(error));
    }
  );
}
