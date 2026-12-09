"""Repository for comments, reviews, and workflow status history."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.idea_comment import IdeaComment
from app.models.idea_review import IdeaReview
from app.models.idea_status_history import IdeaStatusHistory
from app.repositories.base import BaseRepository


class ReviewRepository(BaseRepository[IdeaReview]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(IdeaReview, session)

    async def add_comment(self, comment: IdeaComment) -> IdeaComment:
        self.session.add(comment)
        await self.session.flush()
        stmt = (
            select(IdeaComment)
            .options(selectinload(IdeaComment.author))
            .where(IdeaComment.id == comment.id)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one()

    async def get_comment_by_id(self, comment_id: UUID) -> IdeaComment | None:
        stmt = (
            select(IdeaComment)
            .options(selectinload(IdeaComment.author))
            .where(IdeaComment.id == comment_id, IdeaComment.is_deleted.is_(False))
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def list_comments(
        self, idea_id: UUID, *, offset: int, limit: int
    ) -> tuple[list[IdeaComment], int]:
        stmt = (
            select(IdeaComment)
            .options(selectinload(IdeaComment.author))
            .where(IdeaComment.idea_id == idea_id, IdeaComment.is_deleted.is_(False))
        )
        count_stmt = (
            select(func.count())
            .select_from(IdeaComment)
            .where(IdeaComment.idea_id == idea_id, IdeaComment.is_deleted.is_(False))
        )
        total_res = await self.session.execute(count_stmt)
        total = int(total_res.scalar_one())

        stmt = stmt.order_by(IdeaComment.created_at.asc()).offset(offset).limit(limit)
        res = await self.session.execute(stmt)
        return list(res.scalars().all()), total

    async def add_review(self, review: IdeaReview) -> IdeaReview:
        self.session.add(review)
        await self.session.flush()
        stmt = (
            select(IdeaReview)
            .options(selectinload(IdeaReview.reviewer))
            .where(IdeaReview.id == review.id)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one()

    async def list_reviews(self, idea_id: UUID) -> list[IdeaReview]:
        stmt = (
            select(IdeaReview)
            .options(selectinload(IdeaReview.reviewer))
            .where(IdeaReview.idea_id == idea_id)
            .order_by(IdeaReview.created_at.desc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def add_status_history(
        self, entry: IdeaStatusHistory
    ) -> IdeaStatusHistory:
        self.session.add(entry)
        await self.session.flush()
        stmt = (
            select(IdeaStatusHistory)
            .options(selectinload(IdeaStatusHistory.changer))
            .where(IdeaStatusHistory.id == entry.id)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one()

    async def list_status_history(self, idea_id: UUID) -> list[IdeaStatusHistory]:
        stmt = (
            select(IdeaStatusHistory)
            .options(selectinload(IdeaStatusHistory.changer))
            .where(IdeaStatusHistory.idea_id == idea_id)
            .order_by(IdeaStatusHistory.created_at.asc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
