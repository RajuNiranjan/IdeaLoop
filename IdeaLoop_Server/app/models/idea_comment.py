"""Idea comment model."""

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Boolean, ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.idea import Idea
    from app.models.user import User


class IdeaComment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "idea_comments"
    __table_args__ = (
        Index("ix_idea_comments_idea_created", "idea_id", "created_at"),
    )

    idea_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")

    idea: Mapped["Idea"] = relationship("Idea", back_populates="comments")
    author: Mapped["User"] = relationship("User")
