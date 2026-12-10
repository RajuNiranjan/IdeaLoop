"""AI evaluation persistence and retrieval service."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import OpenAIClientWrapper
from app.ai.evaluation_engine import EvaluationEngine
from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.app_config import AppConfiguration
from app.models.idea_evaluation import IdeaEvaluation
from app.models.user import User
from app.repositories.evaluation_repository import EvaluationRepository
from app.repositories.idea_repository import IdeaRepository
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.utils.enums import AuditAction, NotificationType, Role


class EvaluationService:
    def __init__(
        self,
        session: AsyncSession,
        ai_client: OpenAIClientWrapper | None = None,
    ) -> None:
        self.session = session
        self.idea_repo = IdeaRepository(session)
        self.eval_repo = EvaluationRepository(session)
        self._custom_ai_client = ai_client
        self.audit_service = AuditService(session)
        self.notification_service = NotificationService(session)

    async def trigger_evaluation(
        self,
        *,
        idea_id: UUID,
        actor: User,
        ip_address: str | None = None,
    ) -> IdeaEvaluation:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")

        # Only submitter or ADMIN/SUPERADMIN can trigger AI evaluation calls
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN} and idea.submitted_by != actor.id:
            raise AuthorizationError(
                "Only the idea submitter or an administrator can trigger AI evaluation"
            )

        cfg_res = await self.session.execute(
            select(AppConfiguration).where(AppConfiguration.key == "evaluation_weights")
        )
        cfg = cfg_res.scalar_one_or_none()
        custom_weights = (
            cfg.value
            if cfg
            and isinstance(cfg.value, dict)
            and all(
                k in cfg.value
                for k in ("feasibility", "business_impact", "cost_effort", "strategic_alignment")
            )
            else None
        )

        ai_client = self._custom_ai_client or await OpenAIClientWrapper.for_session(self.session)
        result = await EvaluationEngine(ai_client).evaluate(
            idea_code=idea.idea_code,
            title=idea.title,
            department=idea.department,
            description=idea.description,
            expected_impact=idea.expected_impact,
            weights=custom_weights,
        )

        evaluation = IdeaEvaluation(
            idea_id=idea.id,
            evaluated_by=actor.id,
            feasibility_score=result.output.feasibility_score,
            business_impact_score=result.output.business_impact_score,
            cost_effort_score=result.output.cost_effort_score,
            strategic_alignment_score=result.output.strategic_alignment_score,
            innovation_score=result.output.innovation_score,
            overall_score=result.overall_score,
            feasibility_rationale=result.output.feasibility_rationale,
            business_impact_rationale=result.output.business_impact_rationale,
            cost_effort_rationale=result.output.cost_effort_rationale,
            strategic_alignment_rationale=result.output.strategic_alignment_rationale,
            innovation_rationale=result.output.innovation_rationale,
            strengths=result.output.strengths,
            weaknesses=result.output.weaknesses,
            risks=result.output.risks,
            missing_information=result.output.missing_information,
            weights_used=result.weights_used,
            ai_model=result.model_used,
            prompt_version=result.prompt_version,
        )
        await self.eval_repo.add(evaluation)
        idea.latest_overall_score = result.overall_score

        await self.audit_service.log(
            action=AuditAction.IDEA_EVALUATED,
            entity_type="idea_evaluation",
            entity_id=evaluation.id,
            actor_id=actor.id,
            after_state={
                "idea_id": str(idea.id),
                "overall_score": evaluation.overall_score,
                "ai_model": evaluation.ai_model,
            },
            ip_address=ip_address,
        )

        await self.notification_service.notify_user(
            user_id=idea.submitted_by,
            title=f"AI evaluation ready for {idea.idea_code}",
            message=f"Your idea '{idea.title}' received an overall weighted score of {evaluation.overall_score}/100.",
            notification_type=NotificationType.EVALUATION_COMPLETED,
            reference_type="idea",
            reference_id=idea.id,
        )

        await self.session.commit()
        return evaluation

    async def get_latest_evaluation(self, *, idea_id: UUID) -> IdeaEvaluation:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")
        evaluation = await self.eval_repo.get_latest_for_idea(idea_id)
        if evaluation is None:
            raise NotFoundError("No AI evaluation found for this idea yet")
        return evaluation

    async def list_idea_evaluations(self, *, idea_id: UUID) -> list[IdeaEvaluation]:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")
        return await self.eval_repo.list_for_idea(idea_id)

    async def list_all_evaluations(
        self,
        *,
        offset: int,
        limit: int,
        actor: User,
        idea_id: UUID | None = None,
    ) -> tuple[list[IdeaEvaluation], int]:
        submitted_by = actor.id if actor.role.value == "USER" else None
        return await self.eval_repo.list_all(
            offset=offset,
            limit=limit,
            idea_id=idea_id,
            submitted_by=submitted_by,
        )
