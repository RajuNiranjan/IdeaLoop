"""User management and RBAC administration service."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, BadRequestError, NotFoundError
from app.models.idea import Idea
from app.models.idea_comment import IdeaComment
from app.models.idea_review import IdeaReview
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserActivityResponse, UserProfileUpdate
from app.services.audit_service import AuditService
from app.utils.enums import AuditAction, Role


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)
        self.audit_service = AuditService(session)

    async def get_user_by_id(self, user_id: UUID) -> User:
        user = await self.user_repo.get_by_id_with_oauth(user_id)
        if user is None:
            raise NotFoundError("User not found")
        return user

    async def update_own_profile(
        self,
        *,
        user: User,
        payload: UserProfileUpdate,
        ip_address: str | None = None,
    ) -> User:
        before = {"full_name": user.full_name, "profile_picture": user.profile_picture}
        if payload.full_name is not None:
            user.full_name = payload.full_name
        if payload.profile_picture is not None:
            user.profile_picture = payload.profile_picture

        await self.audit_service.log(
            action=AuditAction.USER_UPDATED,
            entity_type="user",
            entity_id=user.id,
            actor_id=user.id,
            before_state=before,
            after_state={"full_name": user.full_name, "profile_picture": user.profile_picture},
            ip_address=ip_address,
        )
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def list_users(
        self,
        *,
        offset: int,
        limit: int,
        role: Role | None = None,
        is_active: bool | None = None,
        search: str | None = None,
    ) -> tuple[list[User], int]:
        return await self.user_repo.list_users(
            offset=offset, limit=limit, role=role, is_active=is_active, search=search
        )

    async def set_user_active_status(
        self,
        *,
        target_user_id: UUID,
        is_active: bool,
        actor: User,
        reason: str | None = None,
        ip_address: str | None = None,
    ) -> User:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can activate or deactivate users")

        target = await self.get_user_by_id(target_user_id)
        if target.id == actor.id and not is_active:
            raise BadRequestError("You cannot deactivate your own account")

        before = {"is_active": target.is_active}
        target.is_active = is_active
        if not is_active:
            await self.user_repo.revoke_user_sessions(target.id)

        await self.audit_service.log(
            action=AuditAction.USER_STATUS_CHANGED,
            entity_type="user",
            entity_id=target.id,
            actor_id=actor.id,
            before_state=before,
            after_state={"is_active": is_active},
            metadata_info={"reason": reason} if reason else None,
            ip_address=ip_address,
        )
        await self.session.commit()
        await self.session.refresh(target)
        return target

    async def change_user_role(
        self,
        *,
        target_user_id: UUID,
        new_role: Role,
        actor: User,
        reason: str | None = None,
        ip_address: str | None = None,
    ) -> User:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can assign or change user roles")

        target = await self.get_user_by_id(target_user_id)
        if target.id == actor.id and new_role != Role.SUPERADMIN:
            raise BadRequestError("You cannot demote your own SUPERADMIN role")

        if target.role == new_role:
            return target

        before = {"role": target.role.value}
        target.role = new_role

        await self.audit_service.log(
            action=AuditAction.USER_ROLE_CHANGED,
            entity_type="user",
            entity_id=target.id,
            actor_id=actor.id,
            before_state=before,
            after_state={"role": new_role.value},
            metadata_info={"reason": reason} if reason else None,
            ip_address=ip_address,
        )
        await self.session.commit()
        await self.session.refresh(target)
        return target

    async def get_user_activity(self, user_id: UUID) -> UserActivityResponse:
        user = await self.get_user_by_id(user_id)

        ideas_count = int(
            (
                await self.session.execute(
                    select(func.count())
                    .select_from(Idea)
                    .where(Idea.submitted_by == user_id, Idea.is_deleted.is_(False))
                )
            ).scalar_one()
        )
        comments_count = int(
            (
                await self.session.execute(
                    select(func.count())
                    .select_from(IdeaComment)
                    .where(IdeaComment.user_id == user_id, IdeaComment.is_deleted.is_(False))
                )
            ).scalar_one()
        )
        reviews_count = int(
            (
                await self.session.execute(
                    select(func.count())
                    .select_from(IdeaReview)
                    .where(IdeaReview.reviewer_id == user_id)
                )
            ).scalar_one()
        )
        active_sessions = await self.user_repo.count_active_sessions(user_id)

        return UserActivityResponse(
            user_id=user.id,
            ideas_submitted_count=ideas_count,
            comments_count=comments_count,
            reviews_count=reviews_count,
            active_sessions_count=active_sessions,
            last_login_at=user.last_login_at,
        )
