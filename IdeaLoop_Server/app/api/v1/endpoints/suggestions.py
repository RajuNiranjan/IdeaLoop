"""AI improvement suggestions endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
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
from app.schemas.suggestion import ImprovementSuggestionResponse
from app.services.suggestion_service import SuggestionService

router = APIRouter(prefix="/ideas", tags=["AI Suggestions"])

_ai_suggest_rate_limiter = SlidingWindowRateLimiter(max_requests=settings.RATE_LIMIT_AI_PER_MINUTE)


@router.post(
    "/{idea_id}/suggestions/generate",
    response_model=APIResponse[ImprovementSuggestionResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Generate AI improvement suggestions for an idea",
    dependencies=[Depends(rate_limit(_ai_suggest_rate_limiter, "ai_suggestions"))],
)
async def generate_suggestions(
    request: Request,
    idea_id: UUID,
    current_user: User = Depends(require_permission(Permission.SUGGESTION_GENERATE)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[ImprovementSuggestionResponse]:
    service = SuggestionService(db)
    suggestion = await service.generate_suggestions(
        idea_id=idea_id,
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    return APIResponse(
        message="Improvement suggestions generated successfully",
        data=ImprovementSuggestionResponse.model_validate(suggestion),
    )


@router.get(
    "/{idea_id}/suggestions",
    response_model=APIResponse[list[ImprovementSuggestionResponse]],
    summary="List historical AI improvement suggestions for an idea",
)
async def list_suggestions(
    idea_id: UUID,
    _user: User = Depends(require_permission(Permission.SUGGESTION_VIEW)),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[ImprovementSuggestionResponse]]:
    service = SuggestionService(db)
    suggestions = await service.list_suggestions(idea_id=idea_id)
    return APIResponse(
        message="Improvement suggestions retrieved successfully",
        data=[ImprovementSuggestionResponse.model_validate(s) for s in suggestions],
    )
