"""AI Improvement Suggestions model."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, JSONType, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.idea import Idea


class ImprovementSuggestion(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "improvement_suggestions"
    __table_args__ = (
        Index("ix_improvement_suggestions_idea_created", "idea_id", "created_at"),
    )

    idea_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
    )
    generated_by: Mapped[UUID | None] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    mvp_recommendations: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    scope_reduction_suggestions: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    technical_improvements: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    potential_risks: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    edge_cases: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    missing_requirements: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    success_metrics: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    suggested_implementation_approach: Mapped[str] = mapped_column(Text, nullable=False)

    ai_model: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    idea: Mapped["Idea"] = relationship("Idea", back_populates="improvement_suggestions")
