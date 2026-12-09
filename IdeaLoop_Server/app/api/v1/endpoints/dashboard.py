"""Dashboard analytics endpoints powered by SQL aggregations."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, require_permission
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.dashboard import (
    DashboardOverviewResponse,
    DepartmentStatItem,
    ImpactDashboardResponse,
    StatusStatItem,
)
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard & Analytics"])


@router.get(
    "/overview",
    response_model=APIResponse[DashboardOverviewResponse],
    summary="Get overview dashboard metrics",
)
async def get_dashboard_overview(
    current_user: User = Depends(require_permission(Permission.DASHBOARD_USER_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[DashboardOverviewResponse]:
    service = DashboardService(db)
    overview = await service.get_overview(current_user)
    return APIResponse(message="Dashboard overview retrieved", data=overview)


@router.get(
    "/department-stats",
    response_model=APIResponse[list[DepartmentStatItem]],
    summary="Get department-wise idea counts and scores",
)
async def get_department_stats(
    current_user: User = Depends(require_permission(Permission.DASHBOARD_USER_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[DepartmentStatItem]]:
    service = DashboardService(db)
    stats = await service.get_department_stats(current_user)
    return APIResponse(message="Department statistics retrieved", data=stats)


@router.get(
    "/idea-status-stats",
    response_model=APIResponse[list[StatusStatItem]],
    summary="Get idea counts grouped by workflow status",
)
async def get_idea_status_stats(
    current_user: User = Depends(require_permission(Permission.DASHBOARD_USER_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[StatusStatItem]]:
    service = DashboardService(db)
    stats = await service.get_status_stats(current_user)
    return APIResponse(message="Idea status statistics retrieved", data=stats)


@router.get(
    "/impact",
    response_model=APIResponse[ImpactDashboardResponse],
    summary="Get planned vs realised business impact aggregation",
)
async def get_impact_dashboard(
    current_user: User = Depends(require_permission(Permission.DASHBOARD_USER_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[ImpactDashboardResponse]:
    service = DashboardService(db)
    impact = await service.get_impact_stats(current_user)
    return APIResponse(message="Impact analytics retrieved", data=impact)
