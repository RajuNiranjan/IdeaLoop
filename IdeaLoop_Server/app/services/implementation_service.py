"""Implementation project and milestone tracking service."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, BadRequestError, ConflictError, NotFoundError
from app.models.idea_status_history import IdeaStatusHistory
from app.models.implementation_milestone import ImplementationMilestone
from app.models.implementation_project import ImplementationProject
from app.models.user import User
from app.repositories.idea_repository import IdeaRepository
from app.repositories.implementation_repository import ImplementationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.implementation import ImplementationCreate, ImplementationUpdate
from app.schemas.milestone import MilestoneCreate, MilestoneUpdate
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.utils.datetime import utc_now
from app.utils.enums import (
    AuditAction,
    IdeaStatus,
    MilestoneStatus,
    NotificationType,
    ProjectStatus,
    Role,
)


class ImplementationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.impl_repo = ImplementationRepository(session)
        self.idea_repo = IdeaRepository(session)
        self.user_repo = UserRepository(session)
        self.audit_service = AuditService(session)
        self.notification_service = NotificationService(session)

    async def create_project(
        self,
        *,
        payload: ImplementationCreate,
        actor: User,
        ip_address: str | None = None,
    ) -> ImplementationProject:
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can create implementation projects")

        idea = await self.idea_repo.get_by_id_detailed(payload.idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")

        existing = await self.impl_repo.get_by_idea_id(idea.id)
        if existing is not None:
            raise ConflictError("An implementation project already exists for this idea")

        if idea.status != IdeaStatus.APPROVED:
            raise BadRequestError(
                f"Only APPROVED ideas can enter implementation (current status: '{idea.status.value}')"
            )

        owner = await self.user_repo.get_by_id(payload.owner_id)
        if owner is None or not owner.is_active:
            raise NotFoundError("Project owner user not found or inactive")

        if (
            payload.start_date is not None
            and payload.target_completion_date is not None
            and payload.target_completion_date < payload.start_date
        ):
            raise BadRequestError("target_completion_date cannot precede start_date")

        project = ImplementationProject(
            idea_id=idea.id,
            owner_id=owner.id,
            title=payload.title,
            description=payload.description,
            status=ProjectStatus.NOT_STARTED,
            start_date=payload.start_date,
            target_completion_date=payload.target_completion_date,
            progress_percentage=0.0,
        )
        await self.impl_repo.add(project)

        # Transition idea status APPROVED -> IN_IMPLEMENTATION
        idea.status = IdeaStatus.IN_IMPLEMENTATION
        self.session.add(
            IdeaStatusHistory(
                idea_id=idea.id,
                previous_status=IdeaStatus.APPROVED,
                new_status=IdeaStatus.IN_IMPLEMENTATION,
                changed_by=actor.id,
                reason=f"Implementation project '{project.title}' created",
            )
        )

        await self.audit_service.log(
            action=AuditAction.IMPLEMENTATION_CREATED,
            entity_type="implementation_project",
            entity_id=project.id,
            actor_id=actor.id,
            after_state={
                "idea_id": str(idea.id),
                "owner_id": str(owner.id),
                "title": project.title,
            },
            ip_address=ip_address,
        )

        await self.notification_service.notify_user(
            user_id=owner.id,
            title=f"Assigned implementation project for {idea.idea_code}",
            message=f"You were assigned as owner of '{project.title}'.",
            notification_type=NotificationType.IMPLEMENTATION_ASSIGNED,
            reference_type="implementation_project",
            reference_id=project.id,
        )
        if idea.submitted_by != owner.id:
            await self.notification_service.notify_user(
                user_id=idea.submitted_by,
                title=f"{idea.idea_code} entered implementation",
                message=f"Implementation project '{project.title}' has been created for your idea.",
                notification_type=NotificationType.IMPLEMENTATION_ASSIGNED,
                reference_type="implementation_project",
                reference_id=project.id,
            )

        await self.session.commit()
        return await self.impl_repo.get_by_id_detailed(project.id) or project

    async def get_project(self, project_id: UUID) -> ImplementationProject:
        project = await self.impl_repo.get_by_id_detailed(project_id)
        if project is None:
            raise NotFoundError("Implementation project not found")
        return project

    async def list_projects(
        self,
        *,
        offset: int,
        limit: int,
        status: ProjectStatus | None = None,
        owner_id: UUID | None = None,
    ) -> tuple[list[ImplementationProject], int]:
        return await self.impl_repo.list_projects(
            offset=offset, limit=limit, status=status, owner_id=owner_id
        )

    async def update_project(
        self,
        *,
        project_id: UUID,
        payload: ImplementationUpdate,
        actor: User,
        ip_address: str | None = None,
    ) -> ImplementationProject:
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can update implementation projects")

        project = await self.get_project(project_id)
        before = {"status": project.status.value, "owner_id": str(project.owner_id)}

        if payload.owner_id is not None:
            owner = await self.user_repo.get_by_id(payload.owner_id)
            if owner is None or not owner.is_active:
                raise NotFoundError("New project owner not found or inactive")
            project.owner_id = owner.id

        if payload.title is not None:
            project.title = payload.title
        if payload.description is not None:
            project.description = payload.description
        if payload.start_date is not None:
            project.start_date = payload.start_date
        if payload.target_completion_date is not None:
            project.target_completion_date = payload.target_completion_date
        if payload.actual_completion_date is not None:
            project.actual_completion_date = payload.actual_completion_date

        if payload.status is not None:
            project.status = payload.status
            if payload.status == ProjectStatus.COMPLETED:
                if project.actual_completion_date is None:
                    project.actual_completion_date = utc_now().date()
                if not project.milestones:
                    project.progress_percentage = 100.0
                # Also mark parent idea COMPLETED if currently IN_IMPLEMENTATION
                idea = await self.idea_repo.get_by_id_detailed(project.idea_id)
                if idea is not None and idea.status == IdeaStatus.IN_IMPLEMENTATION:
                    idea.status = IdeaStatus.COMPLETED
                    self.session.add(
                        IdeaStatusHistory(
                            idea_id=idea.id,
                            previous_status=IdeaStatus.IN_IMPLEMENTATION,
                            new_status=IdeaStatus.COMPLETED,
                            changed_by=actor.id,
                            reason=f"Implementation project '{project.title}' marked completed",
                        )
                    )

        await self.audit_service.log(
            action=AuditAction.IMPLEMENTATION_UPDATED,
            entity_type="implementation_project",
            entity_id=project.id,
            actor_id=actor.id,
            before_state=before,
            after_state={"status": project.status.value, "owner_id": str(project.owner_id)},
            ip_address=ip_address,
        )
        await self.session.commit()
        return await self.get_project(project.id)

    async def _recalculate_project_progress(
        self, project: ImplementationProject
    ) -> float:
        """Deterministically calculate project progress from milestone completion."""
        milestones = await self.impl_repo.list_milestones_for_project(project.id)
        if not milestones:
            progress = 100.0 if project.status == ProjectStatus.COMPLETED else 0.0
        else:
            completed = sum(1 for m in milestones if m.status == MilestoneStatus.COMPLETED)
            progress = round((completed / len(milestones)) * 100.0, 2)
            if completed > 0 and project.status == ProjectStatus.NOT_STARTED:
                project.status = ProjectStatus.IN_PROGRESS
            elif completed == len(milestones) and project.status != ProjectStatus.COMPLETED:
                project.status = ProjectStatus.COMPLETED
                if project.actual_completion_date is None:
                    project.actual_completion_date = utc_now().date()

        project.progress_percentage = progress
        return progress

    async def create_milestone(
        self,
        *,
        project_id: UUID,
        payload: MilestoneCreate,
        actor: User,
        ip_address: str | None = None,
    ) -> ImplementationMilestone:
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can create milestones")

        project = await self.get_project(project_id)
        milestone = ImplementationMilestone(
            project_id=project.id,
            title=payload.title,
            description=payload.description,
            due_date=payload.due_date,
            sequence=payload.sequence,
            status=MilestoneStatus.PENDING,
        )
        saved = await self.impl_repo.add_milestone(milestone)
        await self._recalculate_project_progress(project)

        await self.audit_service.log(
            action=AuditAction.MILESTONE_CREATED,
            entity_type="implementation_milestone",
            entity_id=saved.id,
            actor_id=actor.id,
            after_state={"project_id": str(project.id), "title": saved.title},
            ip_address=ip_address,
        )
        await self.session.commit()
        await self.session.refresh(saved)
        return saved

    async def update_milestone(
        self,
        *,
        milestone_id: UUID,
        payload: MilestoneUpdate,
        actor: User,
        ip_address: str | None = None,
    ) -> ImplementationMilestone:
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can update milestones")

        milestone = await self.impl_repo.get_milestone_by_id(milestone_id)
        if milestone is None:
            raise NotFoundError("Milestone not found")

        project = await self.get_project(milestone.project_id)
        before_status = milestone.status.value

        if payload.title is not None:
            milestone.title = payload.title
        if payload.description is not None:
            milestone.description = payload.description
        if payload.due_date is not None:
            milestone.due_date = payload.due_date
        if payload.sequence is not None:
            milestone.sequence = payload.sequence
        if payload.status is not None:
            milestone.status = payload.status
            if payload.status == MilestoneStatus.COMPLETED:
                milestone.completed_at = utc_now()
            else:
                milestone.completed_at = None

        await self.session.flush()
        new_progress = await self._recalculate_project_progress(project)
        await self.session.flush()

        # If all milestones completed and parent idea is IN_IMPLEMENTATION, transition idea to COMPLETED
        if project.status == ProjectStatus.COMPLETED:
            idea = await self.idea_repo.get_by_id_detailed(project.idea_id)
            if idea is not None and idea.status == IdeaStatus.IN_IMPLEMENTATION:
                idea.status = IdeaStatus.COMPLETED
                self.session.add(
                    IdeaStatusHistory(
                        idea_id=idea.id,
                        previous_status=IdeaStatus.IN_IMPLEMENTATION,
                        new_status=IdeaStatus.COMPLETED,
                        changed_by=actor.id,
                        reason="All implementation milestones completed",
                    )
                )

        if payload.status == MilestoneStatus.COMPLETED:
            await self.notification_service.notify_user(
                user_id=project.owner_id,
                title=f"Milestone completed: {milestone.title}",
                message=f"Project '{project.title}' progress is now {new_progress}%.",
                notification_type=NotificationType.MILESTONE_COMPLETED,
                reference_type="implementation_project",
                reference_id=project.id,
            )

        await self.audit_service.log(
            action=AuditAction.MILESTONE_UPDATED,
            entity_type="implementation_milestone",
            entity_id=milestone.id,
            actor_id=actor.id,
            before_state={"status": before_status},
            after_state={"status": milestone.status.value, "project_progress": new_progress},
            ip_address=ip_address,
        )
        await self.session.commit()
        await self.session.refresh(milestone)
        return milestone
