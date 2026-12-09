"""Implementation project tracking endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_client_ip, get_db, require_permission
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.implementation import (
    ImplementationCreate,
    ImplementationResponse,
    ImplementationUpdate,
)
from app.services.implementation_service import ImplementationService
from app.utils.enums import ProjectStatus
from app.utils.pagination import PaginationParams, build_pagination_meta, get_pagination_params

router = APIRouter(prefix="/implementations", tags=["Implementations"])


@router.post(
    "",
    response_model=APIResponse[ImplementationResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create an implementation project for an approved idea (ADMIN/SUPERADMIN)",
)
async def create_implementation(
    request: Request,
    payload: ImplementationCreate,
    actor: User = Depends(require_permission(Permission.IMPLEMENTATION_CREATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[ImplementationResponse]:
    service = ImplementationService(db)
    project = await service.create_project(
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Implementation project created successfully",
        data=ImplementationResponse.model_validate(project),
    )


@router.get(
    "",
    response_model=APIResponse[list[ImplementationResponse]],
    summary="List implementation projects",
)
async def list_implementations(
    pagination: PaginationParams = Depends(get_pagination_params),
    status_filter: ProjectStatus | None = Query(default=None, alias="status"),
    owner_id: UUID | None = Query(default=None),
    _user: User = Depends(require_permission(Permission.IMPLEMENTATION_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[ImplementationResponse]]:
    service = ImplementationService(db)
    projects, total = await service.list_projects(
        offset=pagination.offset,
        limit=pagination.page_size,
        status=status_filter,
        owner_id=owner_id,
    )
    return APIResponse(
        message="Implementation projects retrieved successfully",
        data=[ImplementationResponse.model_validate(p) for p in projects],
        meta=build_pagination_meta(total, pagination.page, pagination.page_size),
    )


@router.get(
    "/{project_id}",
    response_model=APIResponse[ImplementationResponse],
    summary="Get implementation project details",
)
async def get_implementation(
    project_id: UUID,
    _user: User = Depends(require_permission(Permission.IMPLEMENTATION_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[ImplementationResponse]:
    service = ImplementationService(db)
    project = await service.get_project(project_id)
    return APIResponse(
        message="Implementation project retrieved successfully",
        data=ImplementationResponse.model_validate(project),
    )


@router.put(
    "/{project_id}",
    response_model=APIResponse[ImplementationResponse],
    summary="Update implementation project (ADMIN/SUPERADMIN)",
)
async def update_implementation(
    request: Request,
    project_id: UUID,
    payload: ImplementationUpdate,
    actor: User = Depends(require_permission(Permission.IMPLEMENTATION_UPDATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[ImplementationResponse]:
    service = ImplementationService(db)
    project = await service.update_project(
        project_id=project_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Implementation project updated successfully",
        data=ImplementationResponse.model_validate(project),
    )
