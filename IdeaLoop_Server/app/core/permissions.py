"""Centralized Role-Based Access Control (RBAC) definitions."""

from enum import StrEnum

from app.utils.enums import Role


class Permission(StrEnum):
    # Profile & Self
    PROFILE_READ = "profile:read"
    PROFILE_UPDATE = "profile:update"

    # Ideas
    IDEA_CREATE = "idea:create"
    IDEA_VIEW_PUBLIC = "idea:view_public"
    IDEA_VIEW_OWN = "idea:view_own"
    IDEA_VIEW_ALL = "idea:view_all"
    IDEA_EDIT_OWN = "idea:edit_own"
    IDEA_EDIT_ANY = "idea:edit_any"
    IDEA_DELETE_OWN = "idea:delete_own"
    IDEA_DELETE_ANY = "idea:delete_any"

    # AI Evaluation, Duplicates & Suggestions
    EVALUATION_VIEW = "evaluation:view"
    EVALUATION_TRIGGER = "evaluation:trigger"
    SUGGESTION_VIEW = "suggestion:view"
    SUGGESTION_GENERATE = "suggestion:generate"
    DUPLICATE_VIEW = "duplicate:view"
    DUPLICATE_MANAGE = "duplicate:manage"
    IDEA_MERGE = "idea:merge"

    # Comments, Reviews & Workflow
    COMMENT_CREATE = "comment:create"
    COMMENT_VIEW = "comment:view"
    COMMENT_MANAGE = "comment:manage"
    REVIEW_CREATE = "review:create"
    REVIEW_VIEW = "review:view"
    REVIEWER_ASSIGN = "reviewer:assign"
    WORKFLOW_DECIDE = "workflow:decide"
    WORKFLOW_HISTORY_VIEW = "workflow:history_view"

    # Implementation & Impact
    IMPLEMENTATION_VIEW = "implementation:view"
    IMPLEMENTATION_CREATE = "implementation:create"
    IMPLEMENTATION_UPDATE = "implementation:update"
    MILESTONE_MANAGE = "milestone:manage"
    IMPACT_VIEW = "impact:view"
    IMPACT_CREATE = "impact:create"
    IMPACT_UPDATE = "impact:update"

    # Dashboard & Notifications
    DASHBOARD_USER_VIEW = "dashboard:user_view"
    DASHBOARD_ADMIN_VIEW = "dashboard:admin_view"
    NOTIFICATION_VIEW = "notification:view"

    # Audit & User Administration
    AUDIT_VIEW = "audit:view"
    USER_LIST = "user:list"
    USER_VIEW_ANY = "user:view_any"
    USER_STATUS_MANAGE = "user:status_manage"
    USER_ROLE_ASSIGN_ADMIN = "user:role_assign_admin"
    USER_ROLE_ASSIGN_SUPERADMIN = "user:role_assign_superadmin"

    # System & AI Configuration
    CONFIG_MANAGE = "config:manage"
    AI_CONFIG_MANAGE = "ai_config:manage"


_USER_PERMISSIONS: frozenset[Permission] = frozenset(
    {
        Permission.PROFILE_READ,
        Permission.PROFILE_UPDATE,
        Permission.IDEA_CREATE,
        Permission.IDEA_VIEW_PUBLIC,
        Permission.IDEA_VIEW_OWN,
        Permission.IDEA_EDIT_OWN,
        Permission.IDEA_DELETE_OWN,
        Permission.EVALUATION_VIEW,
        Permission.EVALUATION_TRIGGER,
        Permission.SUGGESTION_VIEW,
        Permission.SUGGESTION_GENERATE,
        Permission.DUPLICATE_VIEW,
        Permission.COMMENT_CREATE,
        Permission.COMMENT_VIEW,
        Permission.REVIEW_VIEW,
        Permission.WORKFLOW_HISTORY_VIEW,
        Permission.IMPLEMENTATION_VIEW,
        Permission.IMPACT_VIEW,
        Permission.DASHBOARD_USER_VIEW,
        Permission.NOTIFICATION_VIEW,
    }
)

_ADMIN_PERMISSIONS: frozenset[Permission] = _USER_PERMISSIONS | frozenset(
    {
        Permission.IDEA_VIEW_ALL,
        Permission.IDEA_EDIT_ANY,
        Permission.IDEA_DELETE_ANY,
        Permission.DUPLICATE_MANAGE,
        Permission.IDEA_MERGE,
        Permission.COMMENT_MANAGE,
        Permission.REVIEW_CREATE,
        Permission.REVIEWER_ASSIGN,
        Permission.WORKFLOW_DECIDE,
        Permission.IMPLEMENTATION_CREATE,
        Permission.IMPLEMENTATION_UPDATE,
        Permission.MILESTONE_MANAGE,
        Permission.IMPACT_CREATE,
        Permission.IMPACT_UPDATE,
        Permission.DASHBOARD_ADMIN_VIEW,
        Permission.AUDIT_VIEW,
        Permission.USER_LIST,
        Permission.USER_VIEW_ANY,
    }
)

_SUPERADMIN_PERMISSIONS: frozenset[Permission] = _ADMIN_PERMISSIONS | frozenset(
    {
        Permission.USER_STATUS_MANAGE,
        Permission.USER_ROLE_ASSIGN_ADMIN,
        Permission.USER_ROLE_ASSIGN_SUPERADMIN,
        Permission.CONFIG_MANAGE,
        Permission.AI_CONFIG_MANAGE,
    }
)

ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.USER: _USER_PERMISSIONS,
    Role.ADMIN: _ADMIN_PERMISSIONS,
    Role.SUPERADMIN: _SUPERADMIN_PERMISSIONS,
}


def get_permissions_for_role(role: Role) -> frozenset[Permission]:
    return ROLE_PERMISSIONS.get(role, frozenset())


def has_permission(role: Role, permission: Permission) -> bool:
    return permission in get_permissions_for_role(role)
