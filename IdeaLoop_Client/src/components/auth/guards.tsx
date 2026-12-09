"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";

import { PageLoadingSkeleton } from "@/components/common/loading-skeleton";
import { useAuth } from "@/hooks/use-auth";
import { usePermissions } from "@/hooks/use-permissions";
import type { Permission } from "@/lib/permissions";
import type { Role } from "@/types/auth";

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { isInitializing, isAuthenticated } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isInitializing && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isAuthenticated, isInitializing, router]);

  if (isInitializing || !isAuthenticated) {
    return (
      <div className="min-h-screen bg-background p-6">
        <PageLoadingSkeleton />
      </div>
    );
  }

  return <>{children}</>;
}

interface RoleGuardProps {
  allowedRoles: Role[];
  children: ReactNode;
  fallback?: ReactNode;
  redirectToForbidden?: boolean;
}

export function RoleGuard({
  allowedRoles,
  children,
  fallback = null,
  redirectToForbidden = false,
}: RoleGuardProps) {
  const { isInitializing, isAuthenticated } = useAuth();
  const { isRole } = usePermissions();
  const router = useRouter();

  const authorized = isAuthenticated && isRole(...allowedRoles);

  useEffect(() => {
    if (!isInitializing && isAuthenticated && !authorized && redirectToForbidden) {
      router.replace("/forbidden");
    }
  }, [authorized, isAuthenticated, isInitializing, redirectToForbidden, router]);

  if (isInitializing) return null;
  if (!authorized) return <>{fallback}</>;
  return <>{children}</>;
}

interface PermissionGuardProps {
  permission: Permission;
  children: ReactNode;
  fallback?: ReactNode;
  redirectToForbidden?: boolean;
}

export function PermissionGuard({
  permission,
  children,
  fallback = null,
  redirectToForbidden = false,
}: PermissionGuardProps) {
  const { isInitializing, isAuthenticated } = useAuth();
  const { can } = usePermissions();
  const router = useRouter();

  const authorized = isAuthenticated && can(permission);

  useEffect(() => {
    if (!isInitializing && isAuthenticated && !authorized && redirectToForbidden) {
      router.replace("/forbidden");
    }
  }, [authorized, isAuthenticated, isInitializing, redirectToForbidden, router]);

  if (isInitializing) return null;
  if (!authorized) return <>{fallback}</>;
  return <>{children}</>;
}
