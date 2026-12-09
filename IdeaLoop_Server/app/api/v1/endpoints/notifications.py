"""In-app notification endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, require_permission
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.notification import NotificationResponse
from app.services.notification_service import NotificationService
from app.utils.pagination import PaginationParams, build_pagination_meta, get_pagination_params

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get(
    "",
    response_model=APIResponse[list[NotificationResponse]],
    summary="List notifications for the current user",
)
async def list_notifications(
    pagination: PaginationParams = Depends(get_pagination_params),
    unread_only: bool = Query(default=False),
    current_user: User = Depends(require_permission(Permission.NOTIFICATION_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[NotificationResponse]]:
    service = NotificationService(db)
    items, total, unread_count = await service.list_for_user(
        current_user.id,
        offset=pagination.offset,
        limit=pagination.page_size,
        unread_only=unread_only,
    )
    meta = build_pagination_meta(total, pagination.page, pagination.page_size)
    meta["unread_count"] = unread_count
    return APIResponse(
        message="Notifications retrieved successfully",
        data=[NotificationResponse.model_validate(n) for n in items],
        meta=meta,
    )


@router.patch(
    "/{notification_id}/read",
    response_model=APIResponse[NotificationResponse],
    summary="Mark a notification as read",
)
async def mark_notification_read(
    notification_id: UUID,
    current_user: User = Depends(require_permission(Permission.NOTIFICATION_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[NotificationResponse]:
    service = NotificationService(db)
    updated = await service.mark_as_read(notification_id, current_user.id)
    return APIResponse(
        message="Notification marked as read",
        data=NotificationResponse.model_validate(updated),
    )


@router.post(
    "/read-all",
    response_model=APIResponse[dict],
    summary="Mark all notifications for the current user as read",
)
async def mark_all_notifications_read(
    current_user: User = Depends(require_permission(Permission.NOTIFICATION_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    service = NotificationService(db)
    count = await service.mark_all_as_read(current_user.id)
    return APIResponse(
        message="All notifications marked as read",
        data={"marked_read": count},
    )
