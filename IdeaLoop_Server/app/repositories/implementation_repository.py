"""Repository for implementation projects, milestones, and impact metrics."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.impact_metric import ImpactMetric
from app.models.implementation_milestone import ImplementationMilestone
from app.models.implementation_project import ImplementationProject
from app.repositories.base import BaseRepository
from app.utils.enums import ProjectStatus


class ImplementationRepository(BaseRepository[ImplementationProject]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ImplementationProject, session)

    async def get_by_id_detailed(
        self, project_id: UUID
    ) -> ImplementationProject | None:
        stmt = (
            select(ImplementationProject)
            .options(
                selectinload(ImplementationProject.owner),
                selectinload(ImplementationProject.milestones),
            )
            .where(ImplementationProject.id == project_id)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_by_idea_id(self, idea_id: UUID) -> ImplementationProject | None:
        stmt = select(ImplementationProject).where(
            ImplementationProject.idea_id == idea_id
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def list_projects(
        self,
        *,
        offset: int,
        limit: int,
        status: ProjectStatus | None = None,
        owner_id: UUID | None = None,
    ) -> tuple[list[ImplementationProject], int]:
        stmt = select(ImplementationProject).options(
            selectinload(ImplementationProject.owner),
            selectinload(ImplementationProject.milestones),
        )
        count_stmt = select(func.count()).select_from(ImplementationProject)

        filters = []
        if status is not None:
            filters.append(ImplementationProject.status == status)
        if owner_id is not None:
            filters.append(ImplementationProject.owner_id == owner_id)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total_res = await self.session.execute(count_stmt)
        total = int(total_res.scalar_one())

        stmt = (
            stmt.order_by(ImplementationProject.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all()), total

    async def add_milestone(
        self, milestone: ImplementationMilestone
    ) -> ImplementationMilestone:
        self.session.add(milestone)
        await self.session.flush()
        await self.session.refresh(milestone)
        return milestone

    async def get_milestone_by_id(
        self, milestone_id: UUID
    ) -> ImplementationMilestone | None:
        stmt = select(ImplementationMilestone).where(
            ImplementationMilestone.id == milestone_id
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def list_milestones_for_project(
        self, project_id: UUID
    ) -> list[ImplementationMilestone]:
        stmt = (
            select(ImplementationMilestone)
            .where(ImplementationMilestone.project_id == project_id)
            .order_by(ImplementationMilestone.sequence.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def add_impact_metric(self, metric: ImpactMetric) -> ImpactMetric:
        self.session.add(metric)
        await self.session.flush()
        await self.session.refresh(metric)
        return metric

    async def get_impact_metric_by_id(self, metric_id: UUID) -> ImpactMetric | None:
        stmt = select(ImpactMetric).where(ImpactMetric.id == metric_id)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def list_impact_metrics(self, project_id: UUID) -> list[ImpactMetric]:
        stmt = (
            select(ImpactMetric)
            .where(ImpactMetric.project_id == project_id)
            .order_by(ImpactMetric.recorded_at.desc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
