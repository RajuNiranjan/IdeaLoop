"""AI improvement suggestion persistence and retrieval service."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import OpenAIClientWrapper
from app.ai.improvement_engine import ImprovementEngine
from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.improvement_suggestion import ImprovementSuggestion
from app.models.user import User
from app.repositories.evaluation_repository import EvaluationRepository
from app.repositories.idea_repository import IdeaRepository
from app.services.audit_service import AuditService
from app.utils.enums import AuditAction, Role


class SuggestionService:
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

    async def generate_suggestions(
        self,
        *,
        idea_id: UUID,
        actor: User,
        ip_address: str | None = None,
    ) -> ImprovementSuggestion:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")

        if actor.role not in {Role.ADMIN, Role.SUPERADMIN} and idea.submitted_by != actor.id:
            raise AuthorizationError(
                "Only the idea submitter or an administrator can generate AI improvement suggestions"
            )

        ai_client = self._custom_ai_client or await OpenAIClientWrapper.for_session(self.session)
        result = await ImprovementEngine(ai_client).generate_suggestions(
            idea_code=idea.idea_code,
            title=idea.title,
            department=idea.department,
            description=idea.description,
            expected_impact=idea.expected_impact,
        )

        record = ImprovementSuggestion(
            idea_id=idea.id,
            generated_by=actor.id,
            mvp_recommendations=result.output.mvp_recommendations,
            scope_reduction_suggestions=result.output.scope_reduction_suggestions,
            technical_improvements=result.output.technical_improvements,
            potential_risks=result.output.potential_risks,
            edge_cases=result.output.edge_cases,
            missing_requirements=result.output.missing_requirements,
            success_metrics=result.output.success_metrics,
            suggested_implementation_approach=result.output.suggested_implementation_approach,
            ai_model=result.model_used,
            prompt_version=result.prompt_version,
        )
        saved = await self.eval_repo.add_suggestion(record)

        await self.audit_service.log(
            action=AuditAction.IDEA_SUGGESTIONS_GENERATED,
            entity_type="improvement_suggestion",
            entity_id=saved.id,
            actor_id=actor.id,
            after_state={"idea_id": str(idea.id), "ai_model": saved.ai_model},
            ip_address=ip_address,
        )
        await self.session.commit()
        return saved

    async def list_suggestions(self, *, idea_id: UUID) -> list[ImprovementSuggestion]:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")
        return await self.eval_repo.list_suggestions_for_idea(idea_id)
