"""Background AI pipeline triggered on idea submission when auto_ai_on_submit is enabled."""

from uuid import UUID

from app.ai.orchestrator import AIOrchestrator
from app.core.logging import get_logger
from app.database.session import AsyncSessionLocal
from app.models.ai_workflow_run import AIWorkflowRun
from app.repositories.user_repository import UserRepository
from app.services.admin_service import get_runtime_ai_settings
from app.services.duplicate_service import DuplicateService
from app.services.evaluation_service import EvaluationService
from app.services.suggestion_service import SuggestionService
from app.utils.datetime import utc_now
from app.utils.enums import AIWorkflowStatus

logger = get_logger(__name__)


async def run_auto_ai_pipeline(
    idea_id: UUID,
    actor_id: UUID,
    *,
    trigger_type: str = "AUTO_ON_SUBMIT",
    workflow_run_id: UUID | None = None,
) -> None:
    """Run AI evaluation, duplicate detection, and improvement suggestions in the background."""
    async with AsyncSessionLocal() as session:
        actor = await UserRepository(session).get_by_id(actor_id)
        if actor is None or not actor.is_active:
            return

        cfg = await get_runtime_ai_settings(session)
        strategy = str(cfg.get("orchestration_strategy") or "fallback")

        if workflow_run_id is not None:
            workflow_run = await session.get(AIWorkflowRun, workflow_run_id)
        else:
            workflow_run = None

        if workflow_run is None:
            workflow_run = AIWorkflowRun(
                idea_id=idea_id,
                triggered_by=actor_id,
                trigger_type=trigger_type,
                status=AIWorkflowStatus.RUNNING,
                orchestration_strategy=strategy,
                steps_completed=[],
                steps_failed={},
                providers_used=[],
                started_at=utc_now(),
            )
            session.add(workflow_run)
        else:
            workflow_run.status = AIWorkflowStatus.RUNNING
            workflow_run.orchestration_strategy = strategy
            workflow_run.started_at = utc_now()

        await session.commit()
        await session.refresh(workflow_run)

        try:
            orchestrator = await AIOrchestrator.for_session(
                session,
                idea_id=idea_id,
                workflow_run_id=workflow_run.id,
            )
        except Exception as exc:
            workflow_run.status = AIWorkflowStatus.FAILED
            workflow_run.error_message = str(exc)
            workflow_run.completed_at = utc_now()
            await session.commit()
            logger.warning(
                "Auto AI pipeline failed to initialize orchestrator",
                extra={"extra_fields": {"idea_id": str(idea_id), "error": str(exc)}},
            )
            return

        steps_completed: list[str] = []
        steps_failed: dict[str, str] = {}
        results_summary: dict[str, object] = {}

        # Step 1: Evaluation
        try:
            eval_res = await EvaluationService(session, ai_client=orchestrator).trigger_evaluation(
                idea_id=idea_id, actor=actor
            )
            steps_completed.append("evaluation")
            results_summary["overall_score"] = eval_res.overall_score
            results_summary["evaluation_model"] = eval_res.model_used
        except Exception as exc:
            await session.rollback()
            steps_failed["evaluation"] = str(exc)
            logger.warning(
                "Auto AI pipeline evaluation step failed",
                extra={"extra_fields": {"idea_id": str(idea_id), "error": str(exc)}},
            )

        # Step 2: Duplicate detection
        try:
            dup_res = await DuplicateService(session, ai_client=orchestrator).detect_duplicates(
                idea_id=idea_id, actor=actor, refresh_matches=True
            )
            steps_completed.append("duplicates")
            results_summary["duplicate_matches_count"] = len(dup_res.matches)
        except Exception as exc:
            await session.rollback()
            steps_failed["duplicates"] = str(exc)
            logger.warning(
                "Auto AI pipeline duplicates step failed",
                extra={"extra_fields": {"idea_id": str(idea_id), "error": str(exc)}},
            )

        # Step 3: Improvement suggestions
        try:
            sug_res = await SuggestionService(session, ai_client=orchestrator).generate_suggestions(
                idea_id=idea_id, actor=actor
            )
            steps_completed.append("suggestions")
            results_summary["suggestions_model"] = sug_res.model_used
        except Exception as exc:
            await session.rollback()
            steps_failed["suggestions"] = str(exc)
            logger.warning(
                "Auto AI pipeline suggestions step failed",
                extra={"extra_fields": {"idea_id": str(idea_id), "error": str(exc)}},
            )

        # Reload workflow_run in case a rollback occurred during a step
        workflow_run = await session.get(AIWorkflowRun, workflow_run.id)
        if workflow_run is not None:
            workflow_run.steps_completed = steps_completed
            workflow_run.steps_failed = steps_failed
            workflow_run.providers_used = list(orchestrator.providers_used)
            workflow_run.results_summary = results_summary
            workflow_run.completed_at = utc_now()

            if not steps_failed:
                workflow_run.status = AIWorkflowStatus.COMPLETED
                workflow_run.error_message = None
            elif steps_completed:
                workflow_run.status = AIWorkflowStatus.PARTIAL
                workflow_run.error_message = "; ".join(
                    f"{k}: {v}" for k, v in steps_failed.items()
                )
            else:
                workflow_run.status = AIWorkflowStatus.FAILED
                workflow_run.error_message = "; ".join(
                    f"{k}: {v}" for k, v in steps_failed.items()
                )
            await session.commit()
