"""Idea comments endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_client_ip, get_db, require_permission
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentResponse, CommentUpdate
from app.schemas.common import APIResponse
from app.services.review_service import ReviewService
from app.utils.pagination import PaginationParams, build_pagination_meta, get_pagination_params

router = APIRouter(tags=["Comments"])


@router.post(
    "/ideas/{idea_id}/comments",
    response_model=APIResponse[CommentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Add a comment to an idea",
)
async def add_comment(
    request: Request,
    idea_id: UUID,
    payload: CommentCreate,
    current_user: User = Depends(require_permission(Permission.COMMENT_CREATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[CommentResponse]:
    service = ReviewService(db)
    comment = await service.add_comment(
        idea_id=idea_id,
        payload=payload,
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Comment added successfully",
        data=CommentResponse.model_validate(comment),
    )


@router.get(
    "/ideas/{idea_id}/comments",
    response_model=APIResponse[list[CommentResponse]],
    summary="List comments on an idea",
)
async def list_comments(
    idea_id: UUID,
    pagination: PaginationParams = Depends(get_pagination_params),
    _user: User = Depends(require_permission(Permission.COMMENT_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[CommentResponse]]:
    service = ReviewService(db)
    comments, total = await service.list_comments(
        idea_id=idea_id,
        offset=pagination.offset,
        limit=pagination.page_size,
    )
    return APIResponse(
        message="Comments retrieved successfully",
        data=[CommentResponse.model_validate(c) for c in comments],
        meta=build_pagination_meta(total, pagination.page, pagination.page_size),
    )


@router.put(
    "/comments/{comment_id}",
    response_model=APIResponse[CommentResponse],
    summary="Update a comment",
)
async def update_comment(
    comment_id: UUID,
    payload: CommentUpdate,
    current_user: User = Depends(require_permission(Permission.COMMENT_CREATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[CommentResponse]:
    service = ReviewService(db)
    comment = await service.update_comment(
        comment_id=comment_id,
        payload=payload,
        actor=current_user,
    )
    return APIResponse(
        message="Comment updated successfully",
        data=CommentResponse.model_validate(comment),
    )


@router.delete(
    "/comments/{comment_id}",
    response_model=APIResponse[dict],
    summary="Delete a comment",
)
async def delete_comment(
    request: Request,
    comment_id: UUID,
    current_user: User = Depends(require_permission(Permission.COMMENT_CREATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    service = ReviewService(db)
    await service.delete_comment(
        comment_id=comment_id,
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Comment deleted successfully",
        data={"deleted": True, "comment_id": str(comment_id)},
    )
