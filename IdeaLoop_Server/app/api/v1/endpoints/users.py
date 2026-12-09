"""User management endpoints with strict RBAC and privilege escalation protection."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_client_ip,
    get_db,
    require_authenticated_user,
    require_permission,
    require_role,
)
from app.core.exceptions import AuthorizationError
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.user import (
    UserActivityResponse,
    UserProfileUpdate,
    UserResponse,
    UserRoleUpdate,
    UserStatusUpdate,
)
from app.services.user_service import UserService
from app.utils.enums import Role
from app.utils.pagination import PaginationParams, build_pagination_meta, get_pagination_params

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=APIResponse[UserResponse], summary="Get current user profile")
async def get_my_profile(
    current_user: User = Depends(require_authenticated_user),
) -> APIResponse[UserResponse]:
    return APIResponse(
        message="Profile retrieved successfully",
        data=UserResponse.model_validate(current_user),
    )


@router.put("/me", response_model=APIResponse[UserResponse], summary="Update own profile")
async def update_my_profile(
    request: Request,
    payload: UserProfileUpdate,
    current_user: User = Depends(require_permission(Permission.PROFILE_UPDATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[UserResponse]:
    service = UserService(db)
    updated = await service.update_own_profile(
        user=current_user,
        payload=payload,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Profile updated successfully",
        data=UserResponse.model_validate(updated),
    )


@router.get(
    "",
    response_model=APIResponse[list[UserResponse]],
    summary="List platform users (ADMIN/SUPERADMIN)",
)
async def list_users(
    pagination: PaginationParams = Depends(get_pagination_params),
    role: Role | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    _actor: User = Depends(require_permission(Permission.USER_LIST)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[UserResponse]]:
    service = UserService(db)
    users, total = await service.list_users(
        offset=pagination.offset,
        limit=pagination.page_size,
        role=role,
        is_active=is_active,
        search=search,
    )
    return APIResponse(
        message="Users retrieved successfully",
        data=[UserResponse.model_validate(u) for u in users],
        meta=build_pagination_meta(total, pagination.page, pagination.page_size),
    )


@router.get(
    "/{user_id}",
    response_model=APIResponse[UserResponse],
    summary="Get user by ID (own profile or ADMIN/SUPERADMIN)",
)
async def get_user_by_id(
    user_id: UUID,
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[UserResponse]:
    if current_user.id != user_id and current_user.role not in {Role.ADMIN, Role.SUPERADMIN}:
        raise AuthorizationError("You do not have permission to view this user")
    service = UserService(db)
    user = await service.get_user_by_id(user_id)
    return APIResponse(
        message="User retrieved successfully",
        data=UserResponse.model_validate(user),
    )


@router.patch(
    "/{user_id}/status",
    response_model=APIResponse[UserResponse],
    summary="Activate or deactivate a user (SUPERADMIN only)",
)
async def update_user_status(
    request: Request,
    user_id: UUID,
    payload: UserStatusUpdate,
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[UserResponse]:
    service = UserService(db)
    updated = await service.set_user_active_status(
        target_user_id=user_id,
        is_active=payload.is_active,
        actor=actor,
        reason=payload.reason,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="User status updated successfully",
        data=UserResponse.model_validate(updated),
    )


@router.patch(
    "/{user_id}/role",
    response_model=APIResponse[UserResponse],
    summary="Assign or change user role (SUPERADMIN only)",
)
async def update_user_role(
    request: Request,
    user_id: UUID,
    payload: UserRoleUpdate,
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[UserResponse]:
    service = UserService(db)
    updated = await service.change_user_role(
        target_user_id=user_id,
        new_role=payload.role,
        actor=actor,
        reason=payload.reason,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="User role updated successfully",
        data=UserResponse.model_validate(updated),
    )


@router.get(
    "/{user_id}/activity",
    response_model=APIResponse[UserActivityResponse],
    summary="View user activity summary",
)
async def get_user_activity(
    user_id: UUID,
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[UserActivityResponse]:
    if current_user.id != user_id and current_user.role not in {Role.ADMIN, Role.SUPERADMIN}:
        raise AuthorizationError("You do not have permission to view this user's activity")
    service = UserService(db)
    activity = await service.get_user_activity(user_id)
    return APIResponse(
        message="User activity retrieved successfully",
        data=activity,
    )
