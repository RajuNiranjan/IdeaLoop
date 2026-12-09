import type { Role } from "@/types/auth";

export const PERMISSIONS = {
  PROFILE_READ: "profile:read",
  PROFILE_UPDATE: "profile:update",
  IDEAS_CREATE: "ideas:create",
  IDEAS_VIEW: "ideas:view",
  IDEAS_EDIT_OWN: "ideas:edit_own",
  IDEAS_EDIT_ANY: "ideas:edit_any",
  IDEAS_DELETE_OWN: "ideas:delete_own",
  IDEAS_DELETE_ANY: "ideas:delete_any",
  IDEAS_APPROVE: "ideas:approve",
  EVALUATIONS_VIEW: "evaluations:view",
  EVALUATIONS_TRIGGER: "evaluations:trigger",
  SUGGESTIONS_VIEW: "suggestions:view",
  SUGGESTIONS_GENERATE: "suggestions:generate",
  DUPLICATES_VIEW: "duplicates:view",
  DUPLICATES_MANAGE: "duplicates:manage",
  COMMENTS_CREATE: "comments:create",
  REVIEWS_VIEW: "reviews:view",
  REVIEWS_MANAGE: "reviews:manage",
  IMPLEMENTATIONS_VIEW: "implementations:view",
  IMPLEMENTATIONS_MANAGE: "implementations:manage",
  IMPACT_VIEW: "impact:view",
  IMPACT_MANAGE: "impact:manage",
  DASHBOARD_VIEW: "dashboard:view",
  DASHBOARD_ADMIN: "dashboard:admin",
  NOTIFICATIONS_VIEW: "notifications:view",
  USERS_LIST: "users:list",
  USERS_MANAGE: "users:manage",
  AUDIT_VIEW: "audit:view",
  ADMIN_CONFIGURE: "admin:configure",
} as const;

export type Permission = (typeof PERMISSIONS)[keyof typeof PERMISSIONS];

const USER_PERMISSIONS: ReadonlySet<Permission> = new Set([
  PERMISSIONS.PROFILE_READ,
  PERMISSIONS.PROFILE_UPDATE,
  PERMISSIONS.IDEAS_CREATE,
  PERMISSIONS.IDEAS_VIEW,
  PERMISSIONS.IDEAS_EDIT_OWN,
  PERMISSIONS.IDEAS_DELETE_OWN,
  PERMISSIONS.EVALUATIONS_VIEW,
  PERMISSIONS.EVALUATIONS_TRIGGER,
  PERMISSIONS.SUGGESTIONS_VIEW,
  PERMISSIONS.SUGGESTIONS_GENERATE,
  PERMISSIONS.DUPLICATES_VIEW,
  PERMISSIONS.COMMENTS_CREATE,
  PERMISSIONS.REVIEWS_VIEW,
  PERMISSIONS.IMPLEMENTATIONS_VIEW,
  PERMISSIONS.IMPACT_VIEW,
  PERMISSIONS.DASHBOARD_VIEW,
  PERMISSIONS.NOTIFICATIONS_VIEW,
]);

const ADMIN_PERMISSIONS: ReadonlySet<Permission> = new Set([
  ...USER_PERMISSIONS,
  PERMISSIONS.IDEAS_EDIT_ANY,
  PERMISSIONS.IDEAS_DELETE_ANY,
  PERMISSIONS.IDEAS_APPROVE,
  PERMISSIONS.DUPLICATES_MANAGE,
  PERMISSIONS.REVIEWS_MANAGE,
  PERMISSIONS.IMPLEMENTATIONS_MANAGE,
  PERMISSIONS.IMPACT_MANAGE,
  PERMISSIONS.DASHBOARD_ADMIN,
  PERMISSIONS.USERS_LIST,
  PERMISSIONS.AUDIT_VIEW,
]);

const SUPERADMIN_PERMISSIONS: ReadonlySet<Permission> = new Set([
  ...ADMIN_PERMISSIONS,
  PERMISSIONS.USERS_MANAGE,
  PERMISSIONS.ADMIN_CONFIGURE,
]);

export const ROLE_PERMISSION_MAP: Record<Role, ReadonlySet<Permission>> = {
  USER: USER_PERMISSIONS,
  ADMIN: ADMIN_PERMISSIONS,
  SUPERADMIN: SUPERADMIN_PERMISSIONS,
};

export function hasRole(userRole: Role | undefined, allowedRoles: Role[]): boolean {
  if (!userRole) return false;
  return allowedRoles.includes(userRole);
}

export function hasPermission(userRole: Role | undefined, permission: Permission): boolean {
  if (!userRole) return false;
  return ROLE_PERMISSION_MAP[userRole]?.has(permission) ?? false;
}
