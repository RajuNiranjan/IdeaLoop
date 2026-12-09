"""Idea workflow status transition history model."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, UUIDPrimaryKeyMixin
from app.utils.enums import IdeaStatus

if TYPE_CHECKING:
    from app.models.idea import Idea
    from app.models.user import User


class IdeaStatusHistory(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "idea_status_history"
    __table_args__ = (
        Index("ix_idea_status_history_idea_created", "idea_id", "created_at"),
    )

    idea_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
    )
    previous_status: Mapped[IdeaStatus | None] = mapped_column(
        SQLEnum(IdeaStatus, native_enum=False, create_constraint=True, length=32),
        nullable=True,
    )
    new_status: Mapped[IdeaStatus] = mapped_column(
        SQLEnum(IdeaStatus, native_enum=False, create_constraint=True, length=32),
        nullable=False,
    )
    changed_by: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    idea: Mapped["Idea"] = relationship("Idea", back_populates="status_history")
    changer: Mapped["User"] = relationship("User")
