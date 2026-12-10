"""Repository for AI evaluations and improvement suggestions."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.idea import Idea
from app.models.idea_evaluation import IdeaEvaluation
from app.models.improvement_suggestion import ImprovementSuggestion
from app.repositories.base import BaseRepository


class EvaluationRepository(BaseRepository[IdeaEvaluation]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(IdeaEvaluation, session)

    async def get_latest_for_idea(self, idea_id: UUID) -> IdeaEvaluation | None:
        stmt = (
            select(IdeaEvaluation)
            .where(IdeaEvaluation.idea_id == idea_id)
            .order_by(IdeaEvaluation.created_at.desc())
            .limit(1)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def list_for_idea(self, idea_id: UUID) -> list[IdeaEvaluation]:
        stmt = (
            select(IdeaEvaluation)
            .where(IdeaEvaluation.idea_id == idea_id)
            .order_by(IdeaEvaluation.created_at.desc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def list_all(
        self,
        *,
        offset: int,
        limit: int,
        idea_id: UUID | None = None,
        submitted_by: UUID | None = None,
    ) -> tuple[list[IdeaEvaluation], int]:
        stmt = (
            select(IdeaEvaluation)
            .join(Idea, IdeaEvaluation.idea_id == Idea.id)
            .where(Idea.is_deleted.is_(False))
        )
        count_stmt = (
            select(func.count())
            .select_from(IdeaEvaluation)
            .join(Idea, IdeaEvaluation.idea_id == Idea.id)
            .where(Idea.is_deleted.is_(False))
        )

        if idea_id is not None:
            stmt = stmt.where(IdeaEvaluation.idea_id == idea_id)
            count_stmt = count_stmt.where(IdeaEvaluation.idea_id == idea_id)

        if submitted_by is not None:
            stmt = stmt.where(Idea.submitted_by == submitted_by)
            count_stmt = count_stmt.where(Idea.submitted_by == submitted_by)

        total_res = await self.session.execute(count_stmt)
        total = int(total_res.scalar_one())

        stmt = stmt.order_by(IdeaEvaluation.created_at.desc()).offset(offset).limit(limit)
        res = await self.session.execute(stmt)
        return list(res.scalars().all()), total

    async def add_suggestion(
        self, suggestion: ImprovementSuggestion
    ) -> ImprovementSuggestion:
        self.session.add(suggestion)
        await self.session.flush()
        await self.session.refresh(suggestion)
        return suggestion

    async def list_suggestions_for_idea(
        self, idea_id: UUID
    ) -> list[ImprovementSuggestion]:
        stmt = (
            select(ImprovementSuggestion)
            .where(ImprovementSuggestion.idea_id == idea_id)
            .order_by(ImprovementSuggestion.created_at.desc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
