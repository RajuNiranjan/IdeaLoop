"use client";

import { useSelector } from "react-redux";

import { useAuthActions } from "@/providers/auth-provider";
import type { RootState } from "@/store";

export function useAuth() {
  const { status, user, sessionError } = useSelector((state: RootState) => state.auth);
  const actions = useAuthActions();

  return {
    status,
    user,
    sessionError,
    isInitializing: status === "initializing",
    isAuthenticated: status === "authenticated" && user !== null,
    ...actions,
  };
}
