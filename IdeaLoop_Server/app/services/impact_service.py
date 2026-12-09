"""Business impact metrics service tracking planned vs realised value separately."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.impact_metric import ImpactMetric
from app.models.user import User
from app.repositories.implementation_repository import ImplementationRepository
from app.schemas.impact import ImpactMetricCreate, ImpactMetricUpdate
from app.services.audit_service import AuditService
from app.utils.enums import AuditAction, Role


class ImpactService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.impl_repo = ImplementationRepository(session)
        self.audit_service = AuditService(session)

    async def create_metric(
        self,
        *,
        project_id: UUID,
        payload: ImpactMetricCreate,
        actor: User,
        ip_address: str | None = None,
    ) -> ImpactMetric:
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can create impact metrics")

        project = await self.impl_repo.get_by_id_detailed(project_id)
        if project is None:
            raise NotFoundError("Implementation project not found")

        metric = ImpactMetric(
            project_id=project.id,
            metric_name=payload.metric_name,
            metric_description=payload.metric_description,
            unit=payload.unit,
            baseline_value=payload.baseline_value,
            planned_value=payload.planned_value,
            actual_value=payload.actual_value,
            measurement_period=payload.measurement_period,
            recorded_by=actor.id,
        )
        saved = await self.impl_repo.add_impact_metric(metric)

        await self.audit_service.log(
            action=AuditAction.IMPACT_METRIC_CREATED,
            entity_type="impact_metric",
            entity_id=saved.id,
            actor_id=actor.id,
            after_state={
                "project_id": str(project.id),
                "metric_name": saved.metric_name,
                "planned_value": saved.planned_value,
                "actual_value": saved.actual_value,
            },
            ip_address=ip_address,
        )
        await self.session.commit()
        return saved

    async def list_metrics(self, *, project_id: UUID) -> list[ImpactMetric]:
        project = await self.impl_repo.get_by_id_detailed(project_id)
        if project is None:
            raise NotFoundError("Implementation project not found")
        return await self.impl_repo.list_impact_metrics(project_id)

    async def update_metric(
        self,
        *,
        metric_id: UUID,
        payload: ImpactMetricUpdate,
        actor: User,
        ip_address: str | None = None,
    ) -> ImpactMetric:
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can update impact metrics")

        metric = await self.impl_repo.get_impact_metric_by_id(metric_id)
        if metric is None:
            raise NotFoundError("Impact metric not found")

        before = {
            "planned_value": metric.planned_value,
            "actual_value": metric.actual_value,
        }

        if payload.metric_name is not None:
            metric.metric_name = payload.metric_name
        if payload.metric_description is not None:
            metric.metric_description = payload.metric_description
        if payload.unit is not None:
            metric.unit = payload.unit
        if payload.baseline_value is not None:
            metric.baseline_value = payload.baseline_value
        if payload.planned_value is not None:
            metric.planned_value = payload.planned_value
        if payload.actual_value is not None:
            metric.actual_value = payload.actual_value
        if payload.measurement_period is not None:
            metric.measurement_period = payload.measurement_period

        await self.audit_service.log(
            action=AuditAction.IMPACT_METRIC_UPDATED,
            entity_type="impact_metric",
            entity_id=metric.id,
            actor_id=actor.id,
            before_state=before,
            after_state={
                "planned_value": metric.planned_value,
                "actual_value": metric.actual_value,
            },
            ip_address=ip_address,
        )
        await self.session.commit()
        await self.session.refresh(metric)
        return metric
