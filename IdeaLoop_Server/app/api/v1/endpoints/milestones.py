"""Implementation milestone management endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_client_ip, get_db, require_permission
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.milestone import MilestoneCreate, MilestoneResponse, MilestoneUpdate
from app.services.implementation_service import ImplementationService

router = APIRouter(tags=["Milestones"])


@router.post(
    "/implementations/{project_id}/milestones",
    response_model=APIResponse[MilestoneResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a milestone for an implementation project (ADMIN/SUPERADMIN)",
)
async def create_milestone(
    request: Request,
    project_id: UUID,
    payload: MilestoneCreate,
    actor: User = Depends(require_permission(Permission.MILESTONE_MANAGE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[MilestoneResponse]:
    service = ImplementationService(db)
    milestone = await service.create_milestone(
        project_id=project_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Milestone created successfully",
        data=MilestoneResponse.model_validate(milestone),
    )


@router.put(
    "/milestones/{milestone_id}",
    response_model=APIResponse[MilestoneResponse],
    summary="Update a milestone and recalculate project progress (ADMIN/SUPERADMIN)",
)
async def update_milestone(
    request: Request,
    milestone_id: UUID,
    payload: MilestoneUpdate,
    actor: User = Depends(require_permission(Permission.MILESTONE_MANAGE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[MilestoneResponse]:
    service = ImplementationService(db)
    milestone = await service.update_milestone(
        milestone_id=milestone_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Milestone updated successfully",
        data=MilestoneResponse.model_validate(milestone),
    )
