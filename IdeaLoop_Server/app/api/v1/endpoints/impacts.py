"""Business impact metrics endpoints (planned vs realised)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_client_ip, get_db, require_permission
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.impact import ImpactMetricCreate, ImpactMetricResponse, ImpactMetricUpdate
from app.services.impact_service import ImpactService

router = APIRouter(tags=["Business Impact"])


@router.post(
    "/implementations/{project_id}/impact",
    response_model=APIResponse[ImpactMetricResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a business impact metric for an implementation project (ADMIN/SUPERADMIN)",
)
async def create_impact_metric(
    request: Request,
    project_id: UUID,
    payload: ImpactMetricCreate,
    actor: User = Depends(require_permission(Permission.IMPACT_CREATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[ImpactMetricResponse]:
    service = ImpactService(db)
    metric = await service.create_metric(
        project_id=project_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Impact metric recorded successfully",
        data=ImpactMetricResponse.model_validate(metric),
    )


@router.get(
    "/implementations/{project_id}/impact",
    response_model=APIResponse[list[ImpactMetricResponse]],
    summary="List business impact metrics for an implementation project",
)
async def list_impact_metrics(
    project_id: UUID,
    _user: User = Depends(require_permission(Permission.IMPACT_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[ImpactMetricResponse]]:
    service = ImpactService(db)
    metrics = await service.list_metrics(project_id=project_id)
    return APIResponse(
        message="Impact metrics retrieved successfully",
        data=[ImpactMetricResponse.model_validate(m) for m in metrics],
    )


@router.put(
    "/impact/{metric_id}",
    response_model=APIResponse[ImpactMetricResponse],
    summary="Update planned or actual realised values for an impact metric (ADMIN/SUPERADMIN)",
)
async def update_impact_metric(
    request: Request,
    metric_id: UUID,
    payload: ImpactMetricUpdate,
    actor: User = Depends(require_permission(Permission.IMPACT_UPDATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[ImpactMetricResponse]:
    service = ImpactService(db)
    metric = await service.update_metric(
        metric_id=metric_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Impact metric updated successfully",
        data=ImpactMetricResponse.model_validate(metric),
    )
