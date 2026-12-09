"""Implementation project model for approved ideas."""

from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import CheckConstraint, Date, Enum as SQLEnum, Float, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin
from app.utils.enums import ProjectStatus

if TYPE_CHECKING:
    from app.models.idea import Idea
    from app.models.impact_metric import ImpactMetric
    from app.models.implementation_milestone import ImplementationMilestone
    from app.models.user import User


class ImplementationProject(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "implementation_projects"
    __table_args__ = (
        CheckConstraint("progress_percentage >= 0 AND progress_percentage <= 100", name="progress_range"),
        Index("ix_impl_projects_status", "status"),
        Index("ix_impl_projects_owner", "owner_id"),
    )

    idea_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    owner_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ProjectStatus] = mapped_column(
        SQLEnum(ProjectStatus, native_enum=False, create_constraint=True, length=32),
        nullable=False,
        default=ProjectStatus.NOT_STARTED,
        server_default=ProjectStatus.NOT_STARTED.value,
    )
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    target_completion_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    actual_completion_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    progress_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default="0")

    idea: Mapped["Idea"] = relationship("Idea", back_populates="implementation_project")
    owner: Mapped["User"] = relationship("User")
    milestones: Mapped[list["ImplementationMilestone"]] = relationship(
        "ImplementationMilestone",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="ImplementationMilestone.sequence",
    )
    impact_metrics: Mapped[list["ImpactMetric"]] = relationship(
        "ImpactMetric",
        back_populates="project",
        cascade="all, delete-orphan",
    )
