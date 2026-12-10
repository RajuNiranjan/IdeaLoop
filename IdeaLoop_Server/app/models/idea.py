"""Idea model and PostgreSQL sequence for IDEA-001 codes."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SQLEnum,
    Float,
    ForeignKey,
    Index,
    Sequence,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin
from app.utils.enums import IdeaStatus

if TYPE_CHECKING:
    from app.models.ai_workflow_run import AIWorkflowRun
    from app.models.idea_comment import IdeaComment
    from app.models.idea_embedding import IdeaEmbedding
    from app.models.idea_evaluation import IdeaEvaluation
    from app.models.idea_relationship import IdeaRelationship
    from app.models.idea_review import IdeaReview
    from app.models.idea_status_history import IdeaStatusHistory
    from app.models.implementation_project import ImplementationProject
    from app.models.improvement_suggestion import ImprovementSuggestion
    from app.models.user import User

idea_code_seq = Sequence("idea_code_seq", start=1, increment=1, metadata=Base.metadata)


class Idea(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "ideas"
    __table_args__ = (
        Index("ix_ideas_status_deleted", "status", "is_deleted"),
        Index("ix_ideas_department_deleted", "department", "is_deleted"),
        Index("ix_ideas_submitted_by", "submitted_by"),
        Index("ix_ideas_created_at", "created_at"),
        Index("ix_ideas_latest_overall_score", "latest_overall_score"),
    )

    idea_code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    expected_impact: Mapped[str] = mapped_column(Text, nullable=False)
    pain_area: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_by: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    assigned_reviewer_id: Mapped[UUID | None] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[IdeaStatus] = mapped_column(
        SQLEnum(IdeaStatus, native_enum=False, create_constraint=True, length=32),
        nullable=False,
        default=IdeaStatus.SUBMITTED,
        server_default=IdeaStatus.SUBMITTED.value,
    )
    latest_overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    submitter: Mapped["User"] = relationship(
        "User", foreign_keys=[submitted_by], back_populates="submitted_ideas"
    )
    assigned_reviewer: Mapped["User | None"] = relationship(
        "User", foreign_keys=[assigned_reviewer_id], back_populates="assigned_ideas"
    )
    evaluations: Mapped[list["IdeaEvaluation"]] = relationship(
        "IdeaEvaluation", back_populates="idea", cascade="all, delete-orphan"
    )
    embedding_record: Mapped["IdeaEmbedding | None"] = relationship(
        "IdeaEmbedding", back_populates="idea", uselist=False, cascade="all, delete-orphan"
    )
    outgoing_relationships: Mapped[list["IdeaRelationship"]] = relationship(
        "IdeaRelationship",
        foreign_keys="IdeaRelationship.source_idea_id",
        back_populates="source_idea",
        cascade="all, delete-orphan",
    )
    incoming_relationships: Mapped[list["IdeaRelationship"]] = relationship(
        "IdeaRelationship",
        foreign_keys="IdeaRelationship.target_idea_id",
        back_populates="target_idea",
        cascade="all, delete-orphan",
    )
    improvement_suggestions: Mapped[list["ImprovementSuggestion"]] = relationship(
        "ImprovementSuggestion", back_populates="idea", cascade="all, delete-orphan"
    )
    comments: Mapped[list["IdeaComment"]] = relationship(
        "IdeaComment", back_populates="idea", cascade="all, delete-orphan"
    )
    reviews: Mapped[list["IdeaReview"]] = relationship(
        "IdeaReview", back_populates="idea", cascade="all, delete-orphan"
    )
    status_history: Mapped[list["IdeaStatusHistory"]] = relationship(
        "IdeaStatusHistory", back_populates="idea", cascade="all, delete-orphan"
    )
    implementation_project: Mapped["ImplementationProject | None"] = relationship(
        "ImplementationProject", back_populates="idea", uselist=False
    )
    ai_workflow_runs: Mapped[list["AIWorkflowRun"]] = relationship(
        "AIWorkflowRun", back_populates="idea", cascade="all, delete-orphan"
    )

    @property
    def latest_workflow_run(self):
        runs = getattr(self, "ai_workflow_runs", None) or []
        if not runs:
            return None
        return max(runs, key=lambda r: r.created_at)

    @property
    def ai_processing_status(self):
        latest = self.latest_workflow_run
        return latest.status if latest is not None else None
