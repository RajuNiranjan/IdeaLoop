"""Idea workflow state machine, decision enforcement, and status history service."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, BadRequestError, NotFoundError
from app.models.idea_status_history import IdeaStatusHistory
from app.models.user import User
from app.repositories.idea_repository import IdeaRepository
from app.repositories.review_repository import ReviewRepository
from app.schemas.workflow import WorkflowDecisionRequest
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.utils.enums import AuditAction, IdeaStatus, NotificationType, Role

ALLOWED_STATUS_TRANSITIONS: dict[IdeaStatus, frozenset[IdeaStatus]] = {
    IdeaStatus.SUBMITTED: frozenset(
        {
            IdeaStatus.UNDER_REVIEW,
            IdeaStatus.NEEDS_REVISION,
            IdeaStatus.APPROVED,
            IdeaStatus.PARKED,
            IdeaStatus.REJECTED,
        }
    ),
    IdeaStatus.UNDER_REVIEW: frozenset(
        {
            IdeaStatus.NEEDS_REVISION,
            IdeaStatus.APPROVED,
            IdeaStatus.PARKED,
            IdeaStatus.REJECTED,
        }
    ),
    IdeaStatus.NEEDS_REVISION: frozenset(
        {
            IdeaStatus.SUBMITTED,
            IdeaStatus.UNDER_REVIEW,
            IdeaStatus.APPROVED,
            IdeaStatus.PARKED,
            IdeaStatus.REJECTED,
        }
    ),
    IdeaStatus.APPROVED: frozenset(
        {
            IdeaStatus.IN_IMPLEMENTATION,
            IdeaStatus.PARKED,
            IdeaStatus.COMPLETED,
        }
    ),
    IdeaStatus.PARKED: frozenset(
        {
            IdeaStatus.UNDER_REVIEW,
            IdeaStatus.APPROVED,
            IdeaStatus.REJECTED,
        }
    ),
    IdeaStatus.IN_IMPLEMENTATION: frozenset(
        {
            IdeaStatus.COMPLETED,
            IdeaStatus.PARKED,
        }
    ),
    IdeaStatus.COMPLETED: frozenset(),
    IdeaStatus.REJECTED: frozenset({IdeaStatus.UNDER_REVIEW}),
}

REASON_REQUIRED_STATUSES = frozenset({IdeaStatus.REJECTED, IdeaStatus.NEEDS_REVISION})


class WorkflowService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.idea_repo = IdeaRepository(session)
        self.review_repo = ReviewRepository(session)
        self.audit_service = AuditService(session)
        self.notification_service = NotificationService(session)

    async def apply_decision(
        self,
        *,
        idea_id: UUID,
        payload: WorkflowDecisionRequest,
        actor: User,
        ip_address: str | None = None,
    ) -> IdeaStatusHistory:
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can execute workflow decisions")

        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")

        current_status = idea.status
        target_status = payload.new_status

        if current_status == target_status:
            raise BadRequestError(f"Idea is already in status '{target_status.value}'")

        allowed = ALLOWED_STATUS_TRANSITIONS.get(current_status, frozenset())
        if target_status not in allowed:
            raise BadRequestError(
                f"Invalid workflow transition from '{current_status.value}' to '{target_status.value}'"
            )

        reason = payload.reason.strip() if payload.reason else None
        if target_status in REASON_REQUIRED_STATUSES and not reason:
            raise BadRequestError(
                f"A reason is required when transitioning an idea to '{target_status.value}'"
            )

        idea.status = target_status
        history_entry = IdeaStatusHistory(
            idea_id=idea.id,
            previous_status=current_status,
            new_status=target_status,
            changed_by=actor.id,
            reason=reason,
        )
        saved_history = await self.review_repo.add_status_history(history_entry)

        await self.audit_service.log(
            action=AuditAction.IDEA_STATUS_CHANGED,
            entity_type="idea",
            entity_id=idea.id,
            actor_id=actor.id,
            before_state={"status": current_status.value},
            after_state={"status": target_status.value},
            metadata_info={"reason": reason} if reason else None,
            ip_address=ip_address,
        )

        notif_type = NotificationType.STATUS_CHANGED
        if target_status == IdeaStatus.APPROVED:
            notif_type = NotificationType.IDEA_APPROVED
        elif target_status == IdeaStatus.NEEDS_REVISION:
            notif_type = NotificationType.REVISION_REQUESTED

        await self.notification_service.notify_user(
            user_id=idea.submitted_by,
            title=f"{idea.idea_code} status updated to {target_status.value}",
            message=reason or f"Your idea '{idea.title}' moved from {current_status.value} to {target_status.value}.",
            notification_type=notif_type,
            reference_type="idea",
            reference_id=idea.id,
        )

        await self.session.commit()
        return saved_history

    async def get_status_history(self, *, idea_id: UUID) -> list[IdeaStatusHistory]:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")
        return await self.review_repo.list_status_history(idea_id)
