"""In-app notification service."""

from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.notification import Notification
from app.models.user import User
from app.utils.enums import NotificationType, Role


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def notify_user(
        self,
        *,
        user_id: UUID,
        title: str,
        message: str,
        notification_type: NotificationType,
        reference_type: str | None = None,
        reference_id: UUID | None = None,
    ) -> Notification:
        notification = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            reference_type=reference_type,
            reference_id=reference_id,
        )
        self.session.add(notification)
        await self.session.flush()
        return notification

    async def notify_admins(
        self,
        *,
        title: str,
        message: str,
        notification_type: NotificationType,
        reference_type: str | None = None,
        reference_id: UUID | None = None,
        exclude_user_id: UUID | None = None,
    ) -> int:
        stmt = select(User.id).where(
            User.is_active.is_(True),
            User.role.in_([Role.ADMIN, Role.SUPERADMIN]),
        )
        if exclude_user_id is not None:
            stmt = stmt.where(User.id != exclude_user_id)

        res = await self.session.execute(stmt)
        admin_ids = list(res.scalars().all())
        for admin_id in admin_ids:
            self.session.add(
                Notification(
                    user_id=admin_id,
                    title=title,
                    message=message,
                    notification_type=notification_type,
                    reference_type=reference_type,
                    reference_id=reference_id,
                )
            )
        if admin_ids:
            await self.session.flush()
        return len(admin_ids)

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        offset: int,
        limit: int,
        unread_only: bool = False,
    ) -> tuple[list[Notification], int, int]:
        filters = [Notification.user_id == user_id]
        if unread_only:
            filters.append(Notification.is_read.is_(False))

        count_stmt = select(func.count()).select_from(Notification).where(*filters)
        total = int((await self.session.execute(count_stmt)).scalar_one())

        unread_stmt = (
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
        )
        unread_count = int((await self.session.execute(unread_stmt)).scalar_one())

        stmt = (
            select(Notification)
            .where(*filters)
            .order_by(Notification.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        items = list((await self.session.execute(stmt)).scalars().all())
        return items, total, unread_count

    async def mark_as_read(self, notification_id: UUID, user_id: UUID) -> Notification:
        stmt = select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
        notification = (await self.session.execute(stmt)).scalar_one_or_none()
        if notification is None:
            raise NotFoundError("Notification not found")
        notification.is_read = True
        await self.session.commit()
        await self.session.refresh(notification)
        return notification

    async def mark_all_as_read(self, user_id: UUID) -> int:
        stmt = (
            update(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
            .values(is_read=True)
        )
        res = await self.session.execute(stmt)
        await self.session.commit()
        return int(res.rowcount or 0)
