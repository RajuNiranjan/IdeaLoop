"""Background AI pipeline triggered on idea submission when auto_ai_on_submit is enabled."""

from uuid import UUID

from app.core.logging import get_logger
from app.database.session import AsyncSessionLocal
from app.repositories.user_repository import UserRepository
from app.services.duplicate_service import DuplicateService
from app.services.evaluation_service import EvaluationService
from app.services.suggestion_service import SuggestionService

logger = get_logger(__name__)


async def run_auto_ai_pipeline(idea_id: UUID, actor_id: UUID) -> None:
    """Run AI evaluation, duplicate detection, and improvement suggestions in the background."""
    async with AsyncSessionLocal() as session:
        actor = await UserRepository(session).get_by_id(actor_id)
        if actor is None or not actor.is_active:
            return

        for step_name, coro in (
            (
                "evaluation",
                EvaluationService(session).trigger_evaluation(
                    idea_id=idea_id, actor=actor
                ),
            ),
            (
                "duplicates",
                DuplicateService(session).detect_duplicates(
                    idea_id=idea_id, actor=actor, refresh_matches=True
                ),
            ),
            (
                "suggestions",
                SuggestionService(session).generate_suggestions(
                    idea_id=idea_id, actor=actor
                ),
            ),
        ):
            try:
                await coro
            except Exception as exc:
                await session.rollback()
                logger.warning(
                    "Auto AI pipeline step failed",
                    extra={
                        "extra_fields": {
                            "step": step_name,
                            "idea_id": str(idea_id),
                            "error": str(exc),
                        }
                    },
                )
