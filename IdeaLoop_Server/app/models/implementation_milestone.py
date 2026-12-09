"""Implementation milestone model."""

from datetime import date, datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import CheckConstraint, Date, DateTime, Enum as SQLEnum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin
from app.utils.enums import MilestoneStatus

if TYPE_CHECKING:
    from app.models.implementation_project import ImplementationProject


class ImplementationMilestone(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "implementation_milestones"
    __table_args__ = (
        CheckConstraint("sequence >= 1", name="sequence_positive"),
        Index("ix_impl_milestones_project_seq", "project_id", "sequence"),
    )

    project_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("implementation_projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[MilestoneStatus] = mapped_column(
        SQLEnum(MilestoneStatus, native_enum=False, create_constraint=True, length=32),
        nullable=False,
        default=MilestoneStatus.PENDING,
        server_default=MilestoneStatus.PENDING.value,
    )
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    project: Mapped["ImplementationProject"] = relationship(
        "ImplementationProject", back_populates="milestones"
    )
