"""Provider-level AI execution and usage log model."""

from uuid import UUID

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin


class AIExecutionLog(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "ai_execution_logs"
    __table_args__ = (
        Index("ix_ai_execution_logs_provider", "provider"),
        Index("ix_ai_execution_logs_idea_id", "idea_id"),
        Index("ix_ai_execution_logs_created_at", "created_at"),
        Index("ix_ai_execution_logs_status", "status"),
    )

    workflow_run_id: Mapped[UUID | None] = mapped_column(
        GUID,
        ForeignKey("ai_workflow_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    idea_id: Mapped[UUID | None] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="SET NULL"),
        nullable=True,
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    operation: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
