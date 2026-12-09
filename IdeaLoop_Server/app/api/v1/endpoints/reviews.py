"""Formal reviewer feedback endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_client_ip, get_db, require_permission
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.review import ReviewCreate, ReviewResponse
from app.services.review_service import ReviewService

router = APIRouter(prefix="/ideas", tags=["Reviews"])


@router.post(
    "/{idea_id}/reviews",
    response_model=APIResponse[ReviewResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit formal reviewer feedback (ADMIN/SUPERADMIN)",
)
async def create_review(
    request: Request,
    idea_id: UUID,
    payload: ReviewCreate,
    actor: User = Depends(require_permission(Permission.REVIEW_CREATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[ReviewResponse]:
    service = ReviewService(db)
    review = await service.add_review(
        idea_id=idea_id,
        payload=payload,
        reviewer=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Review submitted successfully",
        data=ReviewResponse.model_validate(review),
    )


@router.get(
    "/{idea_id}/reviews",
    response_model=APIResponse[list[ReviewResponse]],
    summary="List formal reviews for an idea",
)
async def list_reviews(
    idea_id: UUID,
    _user: User = Depends(require_permission(Permission.REVIEW_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[ReviewResponse]]:
    service = ReviewService(db)
    reviews = await service.list_reviews(idea_id=idea_id)
    return APIResponse(
        message="Reviews retrieved successfully",
        data=[ReviewResponse.model_validate(r) for r in reviews],
    )
