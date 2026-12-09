"""SQL-aggregated dashboard and analytics service with role-based data visibility."""

from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.idea import Idea
from app.models.impact_metric import ImpactMetric
from app.models.implementation_project import ImplementationProject
from app.models.user import User
from app.schemas.dashboard import (
    DashboardOverviewResponse,
    DepartmentStatItem,
    ImpactDashboardResponse,
    ImpactUnitSummary,
    StatusStatItem,
)
from app.utils.enums import IdeaStatus, ProjectStatus, Role


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _idea_visibility_filter(actor: User):
        base = Idea.is_deleted.is_(False) & (Idea.status != IdeaStatus.DRAFT)
        if actor.role == Role.SUPERADMIN:
            return base
        if actor.role == Role.ADMIN:
            return base & or_(
                Idea.submitted_by == actor.id,
                Idea.assigned_reviewer_id == actor.id,
                Idea.is_shared.is_(True),
            )
        # Regular users see only their own individual submitted ideas on their dashboard
        return base & (Idea.submitted_by == actor.id)

    async def get_overview(self, actor: User) -> DashboardOverviewResponse:
        vis_filter = self._idea_visibility_filter(actor)

        stmt = select(
            func.count(Idea.id).label("total"),
            func.sum(case((Idea.status == IdeaStatus.SUBMITTED, 1), else_=0)).label("submitted"),
            func.sum(case((Idea.status == IdeaStatus.UNDER_REVIEW, 1), else_=0)).label("under_review"),
            func.sum(case((Idea.status == IdeaStatus.NEEDS_REVISION, 1), else_=0)).label("needs_revision"),
            func.sum(case((Idea.status == IdeaStatus.APPROVED, 1), else_=0)).label("approved"),
            func.sum(case((Idea.status == IdeaStatus.PARKED, 1), else_=0)).label("parked"),
            func.sum(case((Idea.status == IdeaStatus.REJECTED, 1), else_=0)).label("rejected"),
            func.sum(case((Idea.status == IdeaStatus.IN_IMPLEMENTATION, 1), else_=0)).label("in_implementation"),
            func.sum(case((Idea.status == IdeaStatus.COMPLETED, 1), else_=0)).label("completed"),
            func.avg(Idea.latest_overall_score).label("avg_score"),
        ).where(vis_filter)

        row = (await self.session.execute(stmt)).one()
        total = int(row.total or 0)
        approved = int(row.approved or 0)
        in_impl = int(row.in_implementation or 0)
        completed = int(row.completed or 0)

        # Ideas that reached approval (approved + in implementation + completed)
        ever_approved = approved + in_impl + completed
        approval_rate = round((ever_approved / total) * 100.0, 2) if total > 0 else 0.0

        visible_idea_ids = select(Idea.id).where(vis_filter)
        visible_project_ids = select(ImplementationProject.id).where(
            ImplementationProject.idea_id.in_(visible_idea_ids)
        )

        projects_count = int(
            (
                await self.session.execute(
                    select(func.count())
                    .select_from(ImplementationProject)
                    .where(ImplementationProject.idea_id.in_(visible_idea_ids))
                )
            ).scalar_one()
        )
        planned_metrics = int(
            (
                await self.session.execute(
                    select(func.count())
                    .select_from(ImpactMetric)
                    .where(ImpactMetric.project_id.in_(visible_project_ids))
                )
            ).scalar_one()
        )
        realised_metrics = int(
            (
                await self.session.execute(
                    select(func.count())
                    .select_from(ImpactMetric)
                    .where(
                        ImpactMetric.project_id.in_(visible_project_ids),
                        ImpactMetric.actual_value.is_not(None),
                    )
                )
            ).scalar_one()
        )

        scope = (
            "organization"
            if actor.role == Role.SUPERADMIN
            else ("assigned_and_owned" if actor.role == Role.ADMIN else "personal")
        )

        return DashboardOverviewResponse(
            scope=scope,
            total_ideas=total,
            submitted_ideas=int(row.submitted or 0),
            under_review_ideas=int(row.under_review or 0),
            needs_revision_ideas=int(row.needs_revision or 0),
            approved_ideas=approved,
            parked_ideas=int(row.parked or 0),
            rejected_ideas=int(row.rejected or 0),
            in_implementation_ideas=in_impl,
            completed_ideas=completed,
            approval_rate_percentage=approval_rate,
            average_evaluation_score=round(float(row.avg_score), 2) if row.avg_score is not None else None,
            total_implementation_projects=projects_count,
            planned_impact_metrics_count=planned_metrics,
            realised_impact_metrics_count=realised_metrics,
        )

    async def get_department_stats(self, actor: User) -> list[DepartmentStatItem]:
        vis_filter = self._idea_visibility_filter(actor)
        stmt = (
            select(
                Idea.department,
                func.count(Idea.id).label("total"),
                func.sum(
                    case(
                        (
                            Idea.status.in_(
                                [
                                    IdeaStatus.APPROVED,
                                    IdeaStatus.IN_IMPLEMENTATION,
                                    IdeaStatus.COMPLETED,
                                ]
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ).label("approved_count"),
                func.avg(Idea.latest_overall_score).label("avg_score"),
            )
            .where(vis_filter)
            .group_by(Idea.department)
            .order_by(func.count(Idea.id).desc())
        )
        rows = (await self.session.execute(stmt)).all()
        return [
            DepartmentStatItem(
                department=row.department,
                count=int(row.total or 0),
                approved_count=int(row.approved_count or 0),
                average_score=round(float(row.avg_score), 2) if row.avg_score is not None else None,
            )
            for row in rows
        ]

    async def get_status_stats(self, actor: User) -> list[StatusStatItem]:
        vis_filter = self._idea_visibility_filter(actor)
        stmt = (
            select(Idea.status, func.count(Idea.id).label("total"))
            .where(vis_filter)
            .group_by(Idea.status)
        )
        rows = (await self.session.execute(stmt)).all()
        counts_map = {row.status: int(row.total) for row in rows}
        return [
            StatusStatItem(status=status, count=counts_map.get(status, 0))
            for status in IdeaStatus
        ]

    async def get_impact_stats(self, actor: User | None = None) -> ImpactDashboardResponse:
        if actor is not None:
            vis_filter = self._idea_visibility_filter(actor)
            visible_idea_ids = select(Idea.id).where(vis_filter)
            visible_project_ids = select(ImplementationProject.id).where(
                ImplementationProject.idea_id.in_(visible_idea_ids)
            )
            proj_stmt = select(
                func.count(ImplementationProject.id).label("total"),
                func.sum(case((ImplementationProject.status == ProjectStatus.COMPLETED, 1), else_=0)).label("completed"),
                func.sum(case((ImplementationProject.status == ProjectStatus.IN_PROGRESS, 1), else_=0)).label("in_progress"),
                func.avg(ImplementationProject.progress_percentage).label("avg_progress"),
            ).where(ImplementationProject.idea_id.in_(visible_idea_ids))
        else:
            visible_project_ids = None
            proj_stmt = select(
                func.count(ImplementationProject.id).label("total"),
                func.sum(case((ImplementationProject.status == ProjectStatus.COMPLETED, 1), else_=0)).label("completed"),
                func.sum(case((ImplementationProject.status == ProjectStatus.IN_PROGRESS, 1), else_=0)).label("in_progress"),
                func.avg(ImplementationProject.progress_percentage).label("avg_progress"),
            )
        proj_row = (await self.session.execute(proj_stmt)).one()

        unit_stmt = (
            select(
                ImpactMetric.unit,
                func.count(ImpactMetric.id).label("metrics_count"),
                func.sum(ImpactMetric.baseline_value).label("total_baseline"),
                func.sum(ImpactMetric.planned_value).label("total_planned"),
                func.sum(func.coalesce(ImpactMetric.actual_value, 0.0)).label("total_realised"),
                func.sum(case((ImpactMetric.actual_value.is_not(None), 1), else_=0)).label("with_actuals"),
            )
            .group_by(ImpactMetric.unit)
            .order_by(ImpactMetric.unit.asc())
        )
        if visible_project_ids is not None:
            unit_stmt = unit_stmt.where(ImpactMetric.project_id.in_(visible_project_ids))
        unit_rows = (await self.session.execute(unit_stmt)).all()

        total_metrics = 0
        metrics_with_actuals = 0
        by_unit: list[ImpactUnitSummary] = []

        for row in unit_rows:
            cnt = int(row.metrics_count or 0)
            actual_cnt = int(row.with_actuals or 0)
            total_metrics += cnt
            metrics_with_actuals += actual_cnt
            planned = float(row.total_planned or 0.0)
            realised = float(row.total_realised or 0.0)
            rate = round((realised / planned) * 100.0, 2) if planned > 0 else None
            by_unit.append(
                ImpactUnitSummary(
                    unit=row.unit,
                    metrics_count=cnt,
                    total_baseline=round(float(row.total_baseline or 0.0), 2),
                    total_planned=round(planned, 2),
                    total_realised=round(realised, 2),
                    realisation_rate_percentage=rate,
                )
            )

        return ImpactDashboardResponse(
            total_projects=int(proj_row.total or 0),
            completed_projects=int(proj_row.completed or 0),
            in_progress_projects=int(proj_row.in_progress or 0),
            average_progress_percentage=round(float(proj_row.avg_progress or 0.0), 2),
            total_metrics=total_metrics,
            metrics_with_actuals=metrics_with_actuals,
            by_unit=by_unit,
        )
