import { createSlice, type PayloadAction } from "@reduxjs/toolkit";

import type { AuthUser } from "@/types/auth";

export type AuthStatus = "initializing" | "authenticated" | "unauthenticated";

interface AuthState {
  status: AuthStatus;
  user: AuthUser | null;
  sessionError: string | null;
}

const initialState: AuthState = {
  status: "initializing",
  user: null,
  sessionError: null,
};

/**
 * Stores non-sensitive session status and current user identity.
 * Refresh tokens remain exclusively in HttpOnly cookies; short-lived access tokens stay in memory.
 */
const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    setAuthInitializing(state) {
      state.status = "initializing";
      state.sessionError = null;
    },
    setAuthenticatedUser(state, action: PayloadAction<AuthUser>) {
      state.status = "authenticated";
      state.user = action.payload;
      state.sessionError = null;
    },
    clearAuthenticatedUser(state, action: PayloadAction<string | null | undefined>) {
      state.status = "unauthenticated";
      state.user = null;
      state.sessionError = action.payload ?? null;
    },
  },
});

export const {
  setAuthInitializing,
  setAuthenticatedUser,
  clearAuthenticatedUser,
} = authSlice.actions;

export default authSlice.reducer;
