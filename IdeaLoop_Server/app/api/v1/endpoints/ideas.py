"""Idea management CRUD endpoints."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_client_ip, get_db, require_permission
from app.core.permissions import Permission
from app.models.ai_workflow_run import AIWorkflowRun
from app.models.app_config import AppConfiguration
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.idea import (
    IdeaAssignReviewerRequest,
    IdeaCreate,
    IdeaListItem,
    IdeaResponse,
    IdeaUpdate,
)
from app.services.admin_service import get_runtime_ai_settings, is_auto_ai_on_submit_enabled
from app.services.ai_pipeline_service import run_auto_ai_pipeline
from app.services.embedding_service import index_idea_embedding
from app.services.idea_service import IdeaService
from app.utils.enums import AIWorkflowStatus, IdeaStatus
from app.utils.pagination import PaginationParams, build_pagination_meta, get_pagination_params

router = APIRouter(prefix="/ideas", tags=["Ideas"])


@router.get("/form-config", response_model=APIResponse[dict[str, bool]])
async def get_idea_form_config(
    _user: User = Depends(require_permission(Permission.IDEA_CREATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, bool]]:
    res = await db.execute(
        select(AppConfiguration).where(AppConfiguration.key == "pain_area_enabled")
    )
    cfg = res.scalar_one_or_none()
    enabled = bool(cfg and isinstance(cfg.value, dict) and cfg.value.get("enabled", False))
    return APIResponse(message="Form config retrieved", data={"pain_area_enabled": enabled})


async def _schedule_auto_ai_if_enabled(
    *,
    db: AsyncSession,
    background_tasks: BackgroundTasks,
    idea_id: UUID,
    actor_id: UUID,
) -> bool:
    auto_ai_enabled = await is_auto_ai_on_submit_enabled(db)
    if not auto_ai_enabled:
        return False

    cfg = await get_runtime_ai_settings(db)
    run = AIWorkflowRun(
        idea_id=idea_id,
        triggered_by=actor_id,
        trigger_type="AUTO_ON_SUBMIT",
        status=AIWorkflowStatus.PENDING,
        orchestration_strategy=str(cfg.get("orchestration_strategy") or "fallback"),
        steps_completed=[],
        steps_failed={},
        providers_used=[],
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)
    background_tasks.add_task(
        run_auto_ai_pipeline,
        idea_id,
        actor_id,
        trigger_type="AUTO_ON_SUBMIT",
        workflow_run_id=run.id,
    )
    return True


@router.post(
    "",
    response_model=APIResponse[IdeaResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new innovation idea or save as draft",
)
async def create_idea(
    request: Request,
    payload: IdeaCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_permission(Permission.IDEA_CREATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[IdeaResponse]:
    service = IdeaService(db)
    idea = await service.create_idea(
        payload=payload,
        submitter=current_user,
        ip_address=get_client_ip(request),
    )
    auto_ai_enabled = False
    if not payload.is_draft:
        auto_ai_enabled = await _schedule_auto_ai_if_enabled(
            db=db,
            background_tasks=background_tasks,
            idea_id=idea.id,
            actor_id=current_user.id,
        )
        if not auto_ai_enabled:
            # The auto-AI pipeline stores the embedding itself; without it, store it here
            # so other people's pre-submit duplicate checks can find this idea.
            background_tasks.add_task(index_idea_embedding, idea.id)
        idea = await service.get_idea(idea_id=idea.id, actor=current_user)

    return APIResponse(
        message="Draft saved successfully" if payload.is_draft else "Idea created successfully",
        data=IdeaResponse.model_validate(idea),
        meta={"auto_ai_on_submit": auto_ai_enabled},
    )


@router.post(
    "/{idea_id}/submit",
    response_model=APIResponse[IdeaResponse],
    summary="Submit a saved draft idea",
)
async def submit_draft_idea(
    request: Request,
    idea_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_permission(Permission.IDEA_CREATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[IdeaResponse]:
    service = IdeaService(db)
    idea = await service.submit_draft(
        idea_id=idea_id,
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    auto_ai_enabled = await _schedule_auto_ai_if_enabled(
        db=db,
        background_tasks=background_tasks,
        idea_id=idea.id,
        actor_id=current_user.id,
    )
    if not auto_ai_enabled:
        background_tasks.add_task(index_idea_embedding, idea.id)
    idea = await service.get_idea(idea_id=idea.id, actor=current_user)
    return APIResponse(
        message="Idea submitted successfully",
        data=IdeaResponse.model_validate(idea),
        meta={"auto_ai_on_submit": auto_ai_enabled},
    )


@router.get(
    "",
    response_model=APIResponse[list[IdeaListItem]],
    summary="List ideas with pagination, filtering, search, and sorting",
)
async def list_ideas(
    pagination: PaginationParams = Depends(get_pagination_params),
    status_filter: IdeaStatus | None = Query(default=None, alias="status"),
    department: str | None = Query(default=None, max_length=120),
    submitted_by: UUID | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
    sort_by: Literal["created_at", "score", "title", "status", "submitted_at", "department"] = Query(
        default="created_at"
    ),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    own_only: bool = Query(default=False),
    drafts_only: bool = Query(default=False),
    current_user: User = Depends(require_permission(Permission.IDEA_VIEW_PUBLIC)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[IdeaListItem]]:
    service = IdeaService(db)
    ideas, total = await service.list_ideas(
        actor=current_user,
        offset=pagination.offset,
        limit=pagination.page_size,
        status=status_filter,
        department=department,
        submitted_by=submitted_by,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        own_only=own_only,
        drafts_only=drafts_only,
    )
    return APIResponse(
        message="Ideas retrieved successfully",
        data=[IdeaListItem.model_validate(i) for i in ideas],
        meta=build_pagination_meta(total, pagination.page, pagination.page_size),
    )


@router.get(
    "/{idea_id}",
    response_model=APIResponse[IdeaResponse],
    summary="Get idea details by ID",
)
async def get_idea(
    idea_id: UUID,
    current_user: User = Depends(require_permission(Permission.IDEA_VIEW_PUBLIC)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[IdeaResponse]:
    service = IdeaService(db)
    idea = await service.get_idea(idea_id=idea_id, actor=current_user)
    return APIResponse(
        message="Idea retrieved successfully",
        data=IdeaResponse.model_validate(idea),
    )


@router.put(
    "/{idea_id}",
    response_model=APIResponse[IdeaResponse],
    summary="Update an idea (ownership & status checked)",
)
async def update_idea(
    request: Request,
    idea_id: UUID,
    payload: IdeaUpdate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_permission(Permission.IDEA_EDIT_OWN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[IdeaResponse]:
    service = IdeaService(db)
    idea = await service.update_idea(
        idea_id=idea_id,
        payload=payload,
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    if idea.status != IdeaStatus.DRAFT:
        # Re-embed edited text so similarity checks compare against the current version.
        background_tasks.add_task(index_idea_embedding, idea.id)
    return APIResponse(
        message="Idea updated successfully",
        data=IdeaResponse.model_validate(idea),
    )


@router.delete(
    "/{idea_id}",
    response_model=APIResponse[dict],
    summary="Soft-delete an idea",
)
async def delete_idea(
    request: Request,
    idea_id: UUID,
    current_user: User = Depends(require_permission(Permission.IDEA_DELETE_OWN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    service = IdeaService(db)
    await service.delete_idea(
        idea_id=idea_id,
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Idea deleted successfully",
        data={"deleted": True, "idea_id": str(idea_id)},
    )


@router.post(
    "/{idea_id}/assign-reviewer",
    response_model=APIResponse[IdeaResponse],
    summary="Assign a reviewer to an idea (ADMIN/SUPERADMIN)",
)
async def assign_reviewer(
    request: Request,
    idea_id: UUID,
    payload: IdeaAssignReviewerRequest,
    actor: User = Depends(require_permission(Permission.REVIEWER_ASSIGN)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[IdeaResponse]:
    service = IdeaService(db)
    idea = await service.assign_reviewer(
        idea_id=idea_id,
        reviewer_id=payload.reviewer_id,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Reviewer assigned successfully",
        data=IdeaResponse.model_validate(idea),
    )
