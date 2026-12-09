"""Business impact metrics tracking planned vs realised impact."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.implementation_project import ImplementationProject
    from app.models.user import User


class ImpactMetric(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "impact_metrics"
    __table_args__ = (
        Index("ix_impact_metrics_project", "project_id"),
    )

    project_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("implementation_projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    metric_name: Mapped[str] = mapped_column(String(200), nullable=False)
    metric_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    unit: Mapped[str] = mapped_column(String(64), nullable=False)
    baseline_value: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    planned_value: Mapped[float] = mapped_column(Float, nullable=False)
    actual_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    measurement_period: Mapped[str] = mapped_column(String(100), nullable=False)
    recorded_by: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    project: Mapped["ImplementationProject"] = relationship(
        "ImplementationProject", back_populates="impact_metrics"
    )
    recorder: Mapped["User"] = relationship("User")
