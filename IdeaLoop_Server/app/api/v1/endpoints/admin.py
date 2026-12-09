"""Administrative endpoints for audit logs and system/AI configuration."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_client_ip, get_db, require_permission, require_role
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.admin import (
    AIConfigUpdate,
    AIExecutionLogsOverviewResponse,
    AIProvidersOverviewResponse,
    AIProvidersUpdateRequest,
    AIWorkflowRunResponse,
    AppConfigResponse,
    AppConfigUpdate,
    AuditLogResponse,
    SSOConfigResponse,
    SSOConfigUpdateRequest,
)
from app.schemas.common import APIResponse
from app.services.admin_service import AdminConfigService
from app.services.audit_service import AuditService
from app.utils.enums import AuditAction, Role
from app.utils.pagination import PaginationParams, build_pagination_meta, get_pagination_params

router = APIRouter(prefix="/admin", tags=["Administration & Audit"])


@router.get(
    "/audit-logs",
    response_model=APIResponse[list[AuditLogResponse]],
    summary="Query immutable audit logs (ADMIN/SUPERADMIN)",
)
async def list_audit_logs(
    pagination: PaginationParams = Depends(get_pagination_params),
    actor_id: UUID | None = Query(default=None),
    action: AuditAction | None = Query(default=None),
    entity_type: str | None = Query(default=None, max_length=64),
    entity_id: str | None = Query(default=None, max_length=64),
    _actor: User = Depends(require_permission(Permission.AUDIT_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[AuditLogResponse]]:
    service = AuditService(db)
    logs, total = await service.list_logs(
        offset=pagination.offset,
        limit=pagination.page_size,
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
    )
    return APIResponse(
        message="Audit logs retrieved successfully",
        data=[AuditLogResponse.model_validate(item) for item in logs],
        meta=build_pagination_meta(total, pagination.page, pagination.page_size),
    )


@router.get(
    "/configs",
    response_model=APIResponse[list[AppConfigResponse]],
    summary="List application configurations (SUPERADMIN only)",
)
async def list_configs(
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[AppConfigResponse]]:
    service = AdminConfigService(db)
    configs = await service.list_configs(actor)
    return APIResponse(
        message="Configurations retrieved successfully",
        data=[AppConfigResponse.model_validate(c) for c in configs],
    )


@router.put(
    "/configs/{key}",
    response_model=APIResponse[AppConfigResponse],
    summary="Upsert an application-level configuration (SUPERADMIN only)",
)
async def upsert_config(
    request: Request,
    key: str,
    payload: AppConfigUpdate,
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[AppConfigResponse]:
    service = AdminConfigService(db)
    config = await service.upsert_config(
        key=key,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Configuration updated successfully",
        data=AppConfigResponse.model_validate(config),
    )


@router.put(
    "/ai-config",
    response_model=APIResponse[AppConfigResponse],
    summary="Update AI configuration settings (SUPERADMIN only)",
)
async def update_ai_config(
    request: Request,
    payload: AIConfigUpdate,
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[AppConfigResponse]:
    service = AdminConfigService(db)
    config = await service.update_ai_config(
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="AI configuration updated successfully",
        data=AppConfigResponse.model_validate(config),
    )


@router.get(
    "/ai-providers",
    response_model=APIResponse[AIProvidersOverviewResponse],
    summary="Get multi-AI provider configuration and availability (SUPERADMIN only)",
)
async def get_ai_providers(
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[AIProvidersOverviewResponse]:
    service = AdminConfigService(db)
    data = await service.get_ai_providers_overview(actor)
    return APIResponse(
        message="AI providers retrieved successfully",
        data=data,
    )


@router.put(
    "/ai-providers",
    response_model=APIResponse[AIProvidersOverviewResponse],
    summary="Update multi-AI provider toggles, orchestration strategy, and auto-AI (SUPERADMIN only)",
)
async def update_ai_providers(
    request: Request,
    payload: AIProvidersUpdateRequest,
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[AIProvidersOverviewResponse]:
    service = AdminConfigService(db)
    data = await service.update_ai_providers(
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="AI provider configuration updated successfully",
        data=data,
    )


@router.get(
    "/sso-config",
    response_model=APIResponse[SSOConfigResponse],
    summary="Get Google & Microsoft SSO configuration (SUPERADMIN only)",
)
async def get_sso_config(
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[SSOConfigResponse]:
    service = AdminConfigService(db)
    data = await service.get_sso_config(actor)
    return APIResponse(
        message="SSO configuration retrieved successfully",
        data=data,
    )


@router.put(
    "/sso-config",
    response_model=APIResponse[SSOConfigResponse],
    summary="Update Google & Microsoft SSO toggles (SUPERADMIN only)",
)
async def update_sso_config(
    request: Request,
    payload: SSOConfigUpdateRequest,
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[SSOConfigResponse]:
    service = AdminConfigService(db)
    data = await service.update_sso_config(
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="SSO configuration updated successfully",
        data=data,
    )


@router.get(
    "/ai-workflows",
    response_model=APIResponse[list[AIWorkflowRunResponse]],
    summary="List background AI workflow execution history (SUPERADMIN only)",
)
async def list_ai_workflows(
    pagination: PaginationParams = Depends(get_pagination_params),
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[AIWorkflowRunResponse]]:
    service = AdminConfigService(db)
    runs, total = await service.list_ai_workflow_runs(
        actor=actor,
        offset=pagination.offset,
        limit=pagination.page_size,
    )
    return APIResponse(
        message="AI workflow runs retrieved successfully",
        data=[AIWorkflowRunResponse.model_validate(r) for r in runs],
        meta=build_pagination_meta(total, pagination.page, pagination.page_size),
    )


@router.get(
    "/ai-logs",
    response_model=APIResponse[AIExecutionLogsOverviewResponse],
    summary="List provider-wise AI execution logs and usage statistics (SUPERADMIN only)",
)
async def list_ai_logs(
    pagination: PaginationParams = Depends(get_pagination_params),
    provider: str | None = Query(default=None, max_length=50),
    actor: User = Depends(require_role(Role.SUPERADMIN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[AIExecutionLogsOverviewResponse]:
    service = AdminConfigService(db)
    overview, total = await service.list_ai_execution_logs(
        actor=actor,
        offset=pagination.offset,
        limit=pagination.page_size,
        provider=provider,
    )
    return APIResponse(
        message="AI execution logs retrieved successfully",
        data=overview,
        meta=build_pagination_meta(total, pagination.page, pagination.page_size),
    )
