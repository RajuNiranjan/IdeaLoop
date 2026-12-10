"""AI Idea Evaluation model."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, JSONType, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.idea import Idea


class IdeaEvaluation(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "idea_evaluations"
    __table_args__ = (
        CheckConstraint("feasibility_score >= 0 AND feasibility_score <= 10", name="feasibility_range"),
        CheckConstraint("business_impact_score >= 0 AND business_impact_score <= 10", name="business_impact_range"),
        CheckConstraint("cost_effort_score >= 0 AND cost_effort_score <= 10", name="cost_effort_range"),
        CheckConstraint("strategic_alignment_score >= 0 AND strategic_alignment_score <= 10", name="strategic_alignment_range"),
        CheckConstraint("overall_score >= 0 AND overall_score <= 100", name="overall_score_range"),
        Index("ix_idea_evaluations_idea_created", "idea_id", "created_at"),
    )

    idea_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
    )
    evaluated_by: Mapped[UUID | None] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    feasibility_score: Mapped[float] = mapped_column(Float, nullable=False)
    business_impact_score: Mapped[float] = mapped_column(Float, nullable=False)
    cost_effort_score: Mapped[float] = mapped_column(Float, nullable=False)
    strategic_alignment_score: Mapped[float] = mapped_column(Float, nullable=False)
    innovation_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)

    feasibility_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    business_impact_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    cost_effort_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    strategic_alignment_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    innovation_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    strengths: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    weaknesses: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    risks: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    missing_information: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    weights_used: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)

    ai_model: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    idea: Mapped["Idea"] = relationship("Idea", back_populates="evaluations")
