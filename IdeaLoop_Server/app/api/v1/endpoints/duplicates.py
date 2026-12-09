"""Duplicate detection, overlap explanation, relationship, and merge endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    SlidingWindowRateLimiter,
    get_client_ip,
    get_db,
    rate_limit,
    require_permission,
)
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.duplicate import (
    DuplicateDetectionResponse,
    IdeaMergeRequest,
    IdeaRelationshipCreate,
    IdeaRelationshipResponse,
    PreSubmitDuplicateCheckRequest,
    PreSubmitDuplicateCheckResponse,
)
from app.services.duplicate_service import DuplicateService

router = APIRouter(prefix="/ideas", tags=["Duplicates & Relationships"])
_duplicate_scan_rate_limiter = SlidingWindowRateLimiter(max_requests=15, window_seconds=60)


@router.post(
    "/check-duplicates",
    response_model=APIResponse[PreSubmitDuplicateCheckResponse],
    summary="Check for similar or overlapping ideas before submission",
    dependencies=[Depends(rate_limit(_duplicate_scan_rate_limiter, "pre_submit_duplicate_scan"))],
)
async def check_pre_submit_duplicates(
    payload: PreSubmitDuplicateCheckRequest,
    current_user: User = Depends(require_permission(Permission.DUPLICATE_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[PreSubmitDuplicateCheckResponse]:
    service = DuplicateService(db)
    result = await service.check_pre_submit_duplicates(payload=payload, actor=current_user)
    return APIResponse(
        message="Pre-submission duplicate check completed",
        data=result,
    )


@router.get(
    "/{idea_id}/duplicates",
    response_model=APIResponse[DuplicateDetectionResponse],
    summary="Detect semantic duplicates/overlaps and list related ideas",
    dependencies=[Depends(rate_limit(_duplicate_scan_rate_limiter, "duplicate_scan"))],
)
async def get_duplicates(
    request: Request,
    idea_id: UUID,
    refresh: bool = Query(default=False, description="Generate embedding and run vector search if configured"),
    current_user: User = Depends(require_permission(Permission.DUPLICATE_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[DuplicateDetectionResponse]:
    service = DuplicateService(db)
    result = await service.detect_duplicates(
        idea_id=idea_id,
        actor=current_user,
        refresh_matches=refresh,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Duplicate analysis retrieved successfully",
        data=result,
    )


@router.post(
    "/{idea_id}/relationships",
    response_model=APIResponse[IdeaRelationshipResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Link or mark two ideas as related or duplicate",
)
async def create_relationship(
    request: Request,
    idea_id: UUID,
    payload: IdeaRelationshipCreate,
    current_user: User = Depends(require_permission(Permission.DUPLICATE_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[IdeaRelationshipResponse]:
    service = DuplicateService(db)
    rel = await service.create_relationship(
        source_idea_id=idea_id,
        payload=payload,
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Idea relationship created successfully",
        data=IdeaRelationshipResponse.model_validate(rel),
    )


@router.delete(
    "/{idea_id}/relationships/{relationship_id}",
    response_model=APIResponse[dict],
    summary="Delete an idea relationship (ADMIN/SUPERADMIN)",
)
async def delete_relationship(
    request: Request,
    idea_id: UUID,
    relationship_id: UUID,
    actor: User = Depends(require_permission(Permission.DUPLICATE_MANAGE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    service = DuplicateService(db)
    await service.delete_relationship(
        idea_id=idea_id,
        relationship_id=relationship_id,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Idea relationship deleted successfully",
        data={"deleted": True, "relationship_id": str(relationship_id)},
    )


@router.post(
    "/{idea_id}/merge",
    response_model=APIResponse[IdeaRelationshipResponse],
    summary="Merge an idea into a target idea with audit history (ADMIN/SUPERADMIN)",
)
async def merge_idea(
    request: Request,
    idea_id: UUID,
    payload: IdeaMergeRequest,
    actor: User = Depends(require_permission(Permission.IDEA_MERGE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[IdeaRelationshipResponse]:
    service = DuplicateService(db)
    rel = await service.merge_ideas(
        source_idea_id=idea_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Idea merged successfully while preserving original record",
        data=IdeaRelationshipResponse.model_validate(rel),
    )
