"""AI Idea Evaluation endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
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
from app.schemas.evaluation import EvaluationResponse
from app.services.evaluation_service import EvaluationService
from app.utils.pagination import PaginationParams, build_pagination_meta, get_pagination_params

router = APIRouter(tags=["AI Evaluations"])

_ai_eval_rate_limiter = SlidingWindowRateLimiter(max_requests=settings.RATE_LIMIT_AI_PER_MINUTE)


@router.post(
    "/ideas/{idea_id}/evaluate",
    response_model=APIResponse[EvaluationResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Trigger AI evaluation for an idea",
    dependencies=[Depends(rate_limit(_ai_eval_rate_limiter, "ai_evaluate"))],
)
async def evaluate_idea(
    request: Request,
    idea_id: UUID,
    current_user: User = Depends(require_permission(Permission.EVALUATION_TRIGGER)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[EvaluationResponse]:
    service = EvaluationService(db)
    evaluation = await service.trigger_evaluation(
        idea_id=idea_id,
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="AI evaluation completed successfully",
        data=EvaluationResponse.model_validate(evaluation),
    )


@router.get(
    "/ideas/{idea_id}/evaluation",
    response_model=APIResponse[EvaluationResponse],
    summary="Get the latest AI evaluation for an idea",
)
async def get_idea_latest_evaluation(
    idea_id: UUID,
    _user: User = Depends(require_permission(Permission.EVALUATION_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[EvaluationResponse]:
    service = EvaluationService(db)
    evaluation = await service.get_latest_evaluation(idea_id=idea_id)
    return APIResponse(
        message="Latest AI evaluation retrieved",
        data=EvaluationResponse.model_validate(evaluation),
    )


@router.get(
    "/ideas/{idea_id}/evaluations",
    response_model=APIResponse[list[EvaluationResponse]],
    summary="Get full AI evaluation history for an idea",
)
async def list_idea_evaluation_history(
    idea_id: UUID,
    _user: User = Depends(require_permission(Permission.EVALUATION_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[EvaluationResponse]]:
    service = EvaluationService(db)
    evaluations = await service.list_idea_evaluations(idea_id=idea_id)
    return APIResponse(
        message="Idea evaluation history retrieved",
        data=[EvaluationResponse.model_validate(e) for e in evaluations],
    )


@router.get(
    "/evaluations",
    response_model=APIResponse[list[EvaluationResponse]],
    summary="List AI evaluations across the platform",
)
async def list_all_evaluations(
    pagination: PaginationParams = Depends(get_pagination_params),
    idea_id: UUID | None = Query(default=None),
    current_user: User = Depends(require_permission(Permission.EVALUATION_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[EvaluationResponse]]:
    service = EvaluationService(db)
    items, total = await service.list_all_evaluations(
        offset=pagination.offset,
        limit=pagination.page_size,
        actor=current_user,
        idea_id=idea_id,
    )
    return APIResponse(
        message="Evaluations retrieved successfully",
        data=[EvaluationResponse.model_validate(e) for e in items],
        meta=build_pagination_meta(total, pagination.page, pagination.page_size),
    )
