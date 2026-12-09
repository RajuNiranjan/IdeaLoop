"use client";

import { useCallback, useEffect, useRef } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useDispatch } from "react-redux";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { authService } from "@/services/auth.service";
import { clearAccessToken, registerSessionExpiredHandler } from "@/services/api/interceptors";
import {
  clearAuthenticatedUser,
  setAuthenticatedUser,
  setAuthInitializing,
} from "@/store/slices/auth.slice";
import type { AppDispatch } from "@/store";

export function AuthInitializer({ children }: { children: React.ReactNode }) {
  const dispatch = useDispatch<AppDispatch>();
  const queryClient = useQueryClient();
  const router = useRouter();
  const pathname = usePathname();
  const initializedRef = useRef(false);

  const handleSessionExpired = useCallback(() => {
    clearAccessToken();
    queryClient.clear();
    dispatch(clearAuthenticatedUser("Session expired"));
    if (pathname !== "/login" && pathname !== "/auth/callback") {
      router.replace("/login?error=session_expired");
    }
  }, [dispatch, pathname, queryClient, router]);

  useEffect(() => {
    registerSessionExpiredHandler(handleSessionExpired);
  }, [handleSessionExpired]);

  useEffect(() => {
    if (initializedRef.current) return;
    initializedRef.current = true;

    // On /auth/callback, the callback page explicitly completes session exchange
    if (pathname === "/auth/callback") {
      return;
    }

    let cancelled = false;
    (async () => {
      dispatch(setAuthInitializing());
      try {
        const refreshed = await authService.refreshSession();
        if (cancelled) return;
        if (refreshed?.user) {
          dispatch(setAuthenticatedUser(refreshed.user));
        } else {
          dispatch(clearAuthenticatedUser(null));
        }
      } catch {
        if (!cancelled) {
          dispatch(clearAuthenticatedUser(null));
        }
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [dispatch, pathname]);

  return <>{children}</>;
}

export function useAuthActions() {
  const dispatch = useDispatch<AppDispatch>();
  const queryClient = useQueryClient();
  const router = useRouter();

  const loginWithGoogle = useCallback(() => {
    window.location.href = authService.getOAuthLoginUrl("google");
  }, []);

  const loginWithMicrosoft = useCallback(() => {
    window.location.href = authService.getOAuthLoginUrl("microsoft");
  }, []);

  const refreshCurrentUser = useCallback(async () => {
    const user = await authService.getCurrentUser();
    dispatch(setAuthenticatedUser(user));
    return user;
  }, [dispatch]);

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } catch {
      // Clear local state regardless of network failure
    } finally {
      clearAccessToken();
      queryClient.clear();
      dispatch(clearAuthenticatedUser(null));
      toast.success("Signed out successfully");
      router.replace("/login");
    }
  }, [dispatch, queryClient, router]);

  const logoutAll = useCallback(async () => {
    try {
      await authService.logoutAll();
    } finally {
      clearAccessToken();
      queryClient.clear();
      dispatch(clearAuthenticatedUser(null));
      toast.success("All sessions revoked");
      router.replace("/login");
    }
  }, [dispatch, queryClient, router]);

  return {
    loginWithGoogle,
    loginWithMicrosoft,
    refreshCurrentUser,
    logout,
    logoutAll,
  };
}
