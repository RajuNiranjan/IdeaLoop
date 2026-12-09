"use client";

import { useCurrentUser } from "@/hooks/use-current-user";
import {
  hasPermission,
  hasRole,
  type Permission,
  ROLE_PERMISSION_MAP,
} from "@/lib/permissions";
import type { Role } from "@/types/auth";

export function usePermissions() {
  const { role } = useCurrentUser();
  return {
    role,
    permissions: role ? ROLE_PERMISSION_MAP[role] : new Set<Permission>(),
    can: (permission: Permission) => hasPermission(role, permission),
    isRole: (...roles: Role[]) => hasRole(role, roles),
  };
}

export function useHasRole(requiredRole: Role | Role[]): boolean {
  const { role } = useCurrentUser();
  const roles = Array.isArray(requiredRole) ? requiredRole : [requiredRole];
  return hasRole(role, roles);
}

export function useHasPermission(permission: Permission): boolean {
  const { role } = useCurrentUser();
  return hasPermission(role, permission);
}
