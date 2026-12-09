"use client";

import { useAuth } from "@/hooks/use-auth";

export function useCurrentUser() {
  const { user, isInitializing, isAuthenticated, refreshCurrentUser } = useAuth();
  return {
    user,
    role: user?.role,
    isLoading: isInitializing,
    isAuthenticated,
    refreshCurrentUser,
  };
}
