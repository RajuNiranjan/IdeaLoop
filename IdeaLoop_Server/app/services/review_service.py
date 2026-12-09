"""Comments and reviewer feedback service."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.idea_comment import IdeaComment
from app.models.idea_review import IdeaReview
from app.models.user import User
from app.repositories.idea_repository import IdeaRepository
from app.repositories.review_repository import ReviewRepository
from app.schemas.comment import CommentCreate, CommentUpdate
from app.schemas.review import ReviewCreate
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.utils.enums import AuditAction, NotificationType, Role


class ReviewService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.idea_repo = IdeaRepository(session)
        self.review_repo = ReviewRepository(session)
        self.audit_service = AuditService(session)
        self.notification_service = NotificationService(session)

    async def add_comment(
        self,
        *,
        idea_id: UUID,
        payload: CommentCreate,
        actor: User,
        ip_address: str | None = None,
    ) -> IdeaComment:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")

        comment = IdeaComment(
            idea_id=idea.id,
            user_id=actor.id,
            comment=payload.comment,
        )
        saved = await self.review_repo.add_comment(comment)

        await self.audit_service.log(
            action=AuditAction.COMMENT_CREATED,
            entity_type="idea_comment",
            entity_id=saved.id,
            actor_id=actor.id,
            after_state={"idea_id": str(idea.id)},
            ip_address=ip_address,
        )

        if idea.submitted_by != actor.id:
            await self.notification_service.notify_user(
                user_id=idea.submitted_by,
                title=f"New comment on {idea.idea_code}",
                message=f"{actor.full_name} commented on '{idea.title}'.",
                notification_type=NotificationType.COMMENT_ADDED,
                reference_type="idea",
                reference_id=idea.id,
            )

        await self.session.commit()
        return saved

    async def list_comments(
        self, *, idea_id: UUID, offset: int, limit: int
    ) -> tuple[list[IdeaComment], int]:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")
        return await self.review_repo.list_comments(idea_id, offset=offset, limit=limit)

    async def update_comment(
        self,
        *,
        comment_id: UUID,
        payload: CommentUpdate,
        actor: User,
    ) -> IdeaComment:
        comment = await self.review_repo.get_comment_by_id(comment_id)
        if comment is None:
            raise NotFoundError("Comment not found")
        if comment.user_id != actor.id and actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("You can only edit your own comments")
        comment.comment = payload.comment
        await self.session.commit()
        await self.session.refresh(comment)
        return comment

    async def delete_comment(
        self,
        *,
        comment_id: UUID,
        actor: User,
        ip_address: str | None = None,
    ) -> None:
        comment = await self.review_repo.get_comment_by_id(comment_id)
        if comment is None:
            raise NotFoundError("Comment not found")
        if comment.user_id != actor.id and actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("You do not have permission to delete this comment")
        comment.is_deleted = True
        await self.audit_service.log(
            action=AuditAction.COMMENT_DELETED,
            entity_type="idea_comment",
            entity_id=comment.id,
            actor_id=actor.id,
            ip_address=ip_address,
        )
        await self.session.commit()

    async def add_review(
        self,
        *,
        idea_id: UUID,
        payload: ReviewCreate,
        reviewer: User,
        ip_address: str | None = None,
    ) -> IdeaReview:
        if reviewer.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can submit formal reviews")

        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")

        review = IdeaReview(
            idea_id=idea.id,
            reviewer_id=reviewer.id,
            recommendation=payload.recommendation,
            feedback=payload.feedback,
        )
        saved = await self.review_repo.add_review(review)

        await self.audit_service.log(
            action=AuditAction.REVIEW_CREATED,
            entity_type="idea_review",
            entity_id=saved.id,
            actor_id=reviewer.id,
            after_state={
                "idea_id": str(idea.id),
                "recommendation": saved.recommendation.value,
            },
            ip_address=ip_address,
        )
        if idea.submitted_by != reviewer.id:
            await self.notification_service.notify_user(
                user_id=idea.submitted_by,
                title=f"Review added for {idea.idea_code}",
                message=f"{reviewer.full_name} added a review ({payload.recommendation.value}).",
                notification_type=NotificationType.REVIEW_ADDED,
                reference_type="idea",
                reference_id=idea.id,
            )

        await self.session.commit()
        return saved

    async def list_reviews(self, *, idea_id: UUID) -> list[IdeaReview]:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")
        return await self.review_repo.list_reviews(idea_id)
