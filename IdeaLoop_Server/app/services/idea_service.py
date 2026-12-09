"""Idea CRUD, ownership validation, and visibility service."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, BadRequestError, NotFoundError
from app.models.idea import Idea
from app.models.idea_status_history import IdeaStatusHistory
from app.models.user import User
from app.repositories.idea_repository import IdeaRepository
from app.repositories.user_repository import UserRepository
from app.schemas.idea import IdeaCreate, IdeaUpdate
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.utils.datetime import utc_now
from app.utils.enums import AuditAction, IdeaStatus, NotificationType, Role

USER_EDITABLE_STATUSES = frozenset({IdeaStatus.SUBMITTED, IdeaStatus.NEEDS_REVISION})
ADMIN_LOCKED_STATUSES = frozenset({IdeaStatus.COMPLETED})


class IdeaService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.idea_repo = IdeaRepository(session)
        self.user_repo = UserRepository(session)
        self.audit_service = AuditService(session)
        self.notification_service = NotificationService(session)

    @staticmethod
    def _can_view_idea(idea: Idea, user: User) -> bool:
        if user.role in {Role.ADMIN, Role.SUPERADMIN}:
            return True
        if idea.submitted_by == user.id:
            return True
        # Regular employees can view non-rejected ideas across the platform for collaboration
        return idea.status != IdeaStatus.REJECTED

    async def create_idea(
        self,
        *,
        payload: IdeaCreate,
        submitter: User,
        ip_address: str | None = None,
    ) -> Idea:
        idea_code = await self.idea_repo.generate_next_idea_code()
        idea = Idea(
            idea_code=idea_code,
            title=payload.title,
            description=payload.description,
            department=payload.department,
            expected_impact=payload.expected_impact,
            submitted_by=submitter.id,
            status=IdeaStatus.SUBMITTED,
            submitted_at=utc_now(),
        )
        await self.idea_repo.add(idea)

        self.session.add(
            IdeaStatusHistory(
                idea_id=idea.id,
                previous_status=None,
                new_status=IdeaStatus.SUBMITTED,
                changed_by=submitter.id,
                reason="Initial idea submission",
            )
        )

        await self.audit_service.log(
            action=AuditAction.IDEA_CREATED,
            entity_type="idea",
            entity_id=idea.id,
            actor_id=submitter.id,
            after_state={
                "idea_code": idea.idea_code,
                "title": idea.title,
                "department": idea.department,
                "status": idea.status.value,
            },
            ip_address=ip_address,
        )

        await self.notification_service.notify_admins(
            title=f"New idea submitted: {idea.idea_code}",
            message=f"{submitter.full_name} submitted '{idea.title}' ({idea.department}).",
            notification_type=NotificationType.IDEA_SUBMITTED,
            reference_type="idea",
            reference_id=idea.id,
            exclude_user_id=submitter.id,
        )

        await self.session.commit()
        return await self.idea_repo.get_by_id_detailed(idea.id) or idea

    async def get_idea(self, *, idea_id: UUID, actor: User) -> Idea:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")
        if not self._can_view_idea(idea, actor):
            raise AuthorizationError("You do not have access to view this idea")
        return idea

    async def list_ideas(
        self,
        *,
        actor: User,
        offset: int,
        limit: int,
        status: IdeaStatus | None = None,
        department: str | None = None,
        submitted_by: UUID | None = None,
        search: str | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        own_only: bool = False,
    ) -> tuple[list[Idea], int]:
        restrict_user_id = actor.id if own_only else None
        ideas, total = await self.idea_repo.list_ideas(
            offset=offset,
            limit=limit,
            status=status,
            department=department,
            submitted_by=submitted_by,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
            restrict_to_user_id=restrict_user_id,
        )
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            visible = [i for i in ideas if self._can_view_idea(i, actor)]
            return visible, total if len(visible) == len(ideas) else len(visible)
        return ideas, total

    async def update_idea(
        self,
        *,
        idea_id: UUID,
        payload: IdeaUpdate,
        actor: User,
        ip_address: str | None = None,
    ) -> Idea:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")

        is_admin = actor.role in {Role.ADMIN, Role.SUPERADMIN}
        if not is_admin:
            if idea.submitted_by != actor.id:
                raise AuthorizationError("You can only edit your own ideas")
            if idea.status not in USER_EDITABLE_STATUSES:
                raise AuthorizationError(
                    f"Ideas in status '{idea.status.value}' cannot be edited by submitters"
                )
        else:
            if idea.status in ADMIN_LOCKED_STATUSES:
                raise BadRequestError("Completed ideas cannot be modified directly")

        before = {
            "title": idea.title,
            "description": idea.description,
            "department": idea.department,
            "expected_impact": idea.expected_impact,
        }

        if payload.title is not None:
            idea.title = payload.title
        if payload.description is not None:
            idea.description = payload.description
        if payload.department is not None:
            idea.department = payload.department
        if payload.expected_impact is not None:
            idea.expected_impact = payload.expected_impact

        # If submitter edits an idea in NEEDS_REVISION, automatically resubmit to SUBMITTED
        if not is_admin and idea.status == IdeaStatus.NEEDS_REVISION:
            prev_status = idea.status
            idea.status = IdeaStatus.SUBMITTED
            self.session.add(
                IdeaStatusHistory(
                    idea_id=idea.id,
                    previous_status=prev_status,
                    new_status=IdeaStatus.SUBMITTED,
                    changed_by=actor.id,
                    reason="Idea revised and resubmitted by author",
                )
            )

        await self.audit_service.log(
            action=AuditAction.IDEA_UPDATED,
            entity_type="idea",
            entity_id=idea.id,
            actor_id=actor.id,
            before_state=before,
            after_state={
                "title": idea.title,
                "description": idea.description,
                "department": idea.department,
                "expected_impact": idea.expected_impact,
                "status": idea.status.value,
            },
            ip_address=ip_address,
        )
        await self.session.commit()
        return await self.idea_repo.get_by_id_detailed(idea.id) or idea

    async def delete_idea(
        self,
        *,
        idea_id: UUID,
        actor: User,
        ip_address: str | None = None,
    ) -> None:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")

        is_admin = actor.role in {Role.ADMIN, Role.SUPERADMIN}
        if not is_admin:
            if idea.submitted_by != actor.id:
                raise AuthorizationError("You can only delete your own ideas")
            if idea.status not in USER_EDITABLE_STATUSES:
                raise AuthorizationError(
                    "Only submitted or revision-requested ideas can be withdrawn by their owner"
                )

        if idea.status in {IdeaStatus.IN_IMPLEMENTATION, IdeaStatus.COMPLETED}:
            raise BadRequestError(
                "Ideas in implementation or completed cannot be deleted"
            )

        idea.is_deleted = True
        idea.deleted_at = utc_now()

        await self.audit_service.log(
            action=AuditAction.IDEA_DELETED,
            entity_type="idea",
            entity_id=idea.id,
            actor_id=actor.id,
            before_state={"idea_code": idea.idea_code, "status": idea.status.value},
            ip_address=ip_address,
        )
        await self.session.commit()

    async def assign_reviewer(
        self,
        *,
        idea_id: UUID,
        reviewer_id: UUID,
        actor: User,
        ip_address: str | None = None,
    ) -> Idea:
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can assign reviewers")

        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")

        reviewer = await self.user_repo.get_by_id(reviewer_id)
        if reviewer is None or not reviewer.is_active:
            raise NotFoundError("Reviewer user not found or inactive")
        if reviewer.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise BadRequestError("Assigned reviewer must have ADMIN or SUPERADMIN role")

        prev_reviewer = str(idea.assigned_reviewer_id) if idea.assigned_reviewer_id else None
        idea.assigned_reviewer_id = reviewer.id

        await self.audit_service.log(
            action=AuditAction.IDEA_REVIEWER_ASSIGNED,
            entity_type="idea",
            entity_id=idea.id,
            actor_id=actor.id,
            before_state={"assigned_reviewer_id": prev_reviewer},
            after_state={"assigned_reviewer_id": str(reviewer.id)},
            ip_address=ip_address,
        )
        await self.notification_service.notify_user(
            user_id=reviewer.id,
            title=f"Assigned to review {idea.idea_code}",
            message=f"You have been assigned to review '{idea.title}'.",
            notification_type=NotificationType.REVIEW_ADDED,
            reference_type="idea",
            reference_id=idea.id,
        )
        await self.session.commit()
        return await self.idea_repo.get_by_id_detailed(idea.id) or idea
