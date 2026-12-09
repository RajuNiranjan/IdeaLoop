"""Workflow decision and status history endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_client_ip, get_db, require_permission
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.workflow import StatusHistoryResponse, WorkflowDecisionRequest
from app.services.workflow_service import WorkflowService

router = APIRouter(prefix="/ideas", tags=["Workflow"])


@router.post(
    "/{idea_id}/decision",
    response_model=APIResponse[StatusHistoryResponse],
    summary="Execute an idea workflow status transition (ADMIN/SUPERADMIN)",
)
async def decide_idea_workflow(
    request: Request,
    idea_id: UUID,
    payload: WorkflowDecisionRequest,
    actor: User = Depends(require_permission(Permission.WORKFLOW_DECIDE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[StatusHistoryResponse]:
    service = WorkflowService(db)
    entry = await service.apply_decision(
        idea_id=idea_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Workflow decision recorded successfully",
        data=StatusHistoryResponse.model_validate(entry),
    )


@router.get(
    "/{idea_id}/history",
    response_model=APIResponse[list[StatusHistoryResponse]],
    summary="Get full workflow status transition history for an idea",
)
async def get_idea_history(
    idea_id: UUID,
    _user: User = Depends(require_permission(Permission.WORKFLOW_HISTORY_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[StatusHistoryResponse]]:
    service = WorkflowService(db)
    history = await service.get_status_history(idea_id=idea_id)
    return APIResponse(
        message="Idea status history retrieved successfully",
        data=[StatusHistoryResponse.model_validate(h) for h in history],
    )
