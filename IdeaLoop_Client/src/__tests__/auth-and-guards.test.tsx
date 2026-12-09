import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Provider } from "react-redux";

import { PermissionGuard, ProtectedRoute, RoleGuard } from "@/components/auth/guards";
import { Sidebar } from "@/components/layout/sidebar";
import { PERMISSIONS } from "@/lib/permissions";
import { makeStore } from "@/store";
import { clearAuthenticatedUser, setAuthenticatedUser } from "@/store/slices/auth.slice";
import type { AuthUser } from "@/types/auth";
import LoginPage from "@/app/(auth)/login/page";

const replaceMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: replaceMock, push: vi.fn(), back: vi.fn() }),
  usePathname: () => "/dashboard",
  useSearchParams: () => new URLSearchParams(),
}));

vi.mock("@tanstack/react-query", async () => {
  const actual = await vi.importActual<typeof import("@tanstack/react-query")>(
    "@tanstack/react-query"
  );
  return {
    ...actual,
    useQueryClient: () => ({ clear: vi.fn(), invalidateQueries: vi.fn() }),
  };
});

function buildUser(role: AuthUser["role"]): AuthUser {
  return {
    id: "user-1",
    full_name: "Test Employee",
    email: "employee@example.com",
    profile_picture: null,
    is_active: true,
    is_verified: true,
    role,
    last_login_at: null,
    created_at: "2026-12-01T00:00:00Z",
    oauth_accounts: [],
  };
}

describe("Login, ProtectedRoute, and RBAC navigation", () => {
  beforeEach(() => {
    replaceMock.mockReset();
  });

  it("renders Google and Microsoft OAuth login buttons without email/password inputs", () => {
    const store = makeStore();
    store.dispatch(clearAuthenticatedUser(null));
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <Provider store={store}>
          <LoginPage />
        </Provider>
      </QueryClientProvider>
    );

    expect(screen.getByRole("button", { name: /continue with google/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /continue with microsoft/i })).toBeInTheDocument();
    expect(screen.queryByLabelText(/password/i)).not.toBeInTheDocument();
  });

  it("redirects unauthenticated users away from ProtectedRoute", () => {
    const store = makeStore();
    store.dispatch(clearAuthenticatedUser(null));

    render(
      <Provider store={store}>
        <ProtectedRoute>
          <div>Secret Dashboard</div>
        </ProtectedRoute>
      </Provider>
    );

    expect(screen.queryByText("Secret Dashboard")).not.toBeInTheDocument();
    expect(replaceMock).toHaveBeenCalledWith("/login");
  });

  it("hides ADMIN and SUPERADMIN links from USER sidebar", () => {
    const store = makeStore();
    store.dispatch(setAuthenticatedUser(buildUser("USER")));

    render(
      <Provider store={store}>
        <Sidebar />
      </Provider>
    );

    expect(screen.getByText("Dashboard")).toBeInTheDocument();
    expect(screen.getByText("Drafts")).toBeInTheDocument();
    expect(screen.getByText("Submitted Ideas")).toBeInTheDocument();
    expect(screen.queryByText("Reviews")).not.toBeInTheDocument();
    expect(screen.queryByText("Super Admin")).not.toBeInTheDocument();
  });

  it("enforces RoleGuard and PermissionGuard accurately", () => {
    const store = makeStore();
    store.dispatch(setAuthenticatedUser(buildUser("ADMIN")));

    render(
      <Provider store={store}>
        <RoleGuard allowedRoles={["ADMIN", "SUPERADMIN"]}>
          <div>Admin Panel</div>
        </RoleGuard>
        <PermissionGuard permission={PERMISSIONS.ADMIN_CONFIGURE}>
          <div>SuperAdmin Only</div>
        </PermissionGuard>
      </Provider>
    );

    expect(screen.getByText("Admin Panel")).toBeInTheDocument();
    expect(screen.queryByText("SuperAdmin Only")).not.toBeInTheDocument();
  });
});
