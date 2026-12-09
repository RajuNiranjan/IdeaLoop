"""Idea review feedback model."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, UUIDPrimaryKeyMixin
from app.utils.enums import ReviewRecommendation

if TYPE_CHECKING:
    from app.models.idea import Idea
    from app.models.user import User


class IdeaReview(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "idea_reviews"
    __table_args__ = (
        Index("ix_idea_reviews_idea_created", "idea_id", "created_at"),
    )

    idea_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
    )
    reviewer_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    recommendation: Mapped[ReviewRecommendation] = mapped_column(
        SQLEnum(ReviewRecommendation, native_enum=False, create_constraint=True, length=32),
        nullable=False,
    )
    feedback: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    idea: Mapped["Idea"] = relationship("Idea", back_populates="reviews")
    reviewer: Mapped["User"] = relationship("User")
