"""AI Workflow Run tracking model for background idea processing."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin
from app.utils.enums import AIWorkflowStatus

if TYPE_CHECKING:
    from app.models.idea import Idea
    from app.models.user import User


class AIWorkflowRun(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "ai_workflow_runs"
    __table_args__ = (
        Index("ix_ai_workflow_runs_idea_id", "idea_id"),
        Index("ix_ai_workflow_runs_status", "status"),
        Index("ix_ai_workflow_runs_created_at", "created_at"),
    )

    idea_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
    )
    triggered_by: Mapped[UUID | None] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    trigger_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="AUTO_ON_SUBMIT"
    )
    status: Mapped[AIWorkflowStatus] = mapped_column(
        SQLEnum(AIWorkflowStatus, native_enum=False, create_constraint=True, length=32),
        nullable=False,
        default=AIWorkflowStatus.PENDING,
        server_default=AIWorkflowStatus.PENDING.value,
    )
    orchestration_strategy: Mapped[str] = mapped_column(
        String(32), nullable=False, default="fallback"
    )
    steps_completed: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    steps_failed: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    providers_used: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    results_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    idea: Mapped["Idea"] = relationship("Idea", back_populates="ai_workflow_runs")
    actor: Mapped["User | None"] = relationship("User", foreign_keys=[triggered_by])
