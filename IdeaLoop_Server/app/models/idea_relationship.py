"""Idea relationship / duplicate / overlap model."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SQLEnum,
    Float,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, UUIDPrimaryKeyMixin
from app.utils.enums import RelationshipType

if TYPE_CHECKING:
    from app.models.idea import Idea


class IdeaRelationship(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "idea_relationships"
    __table_args__ = (
        CheckConstraint("source_idea_id <> target_idea_id", name="no_self_relationship"),
        CheckConstraint("similarity_score IS NULL OR (similarity_score >= 0 AND similarity_score <= 1)", name="similarity_score_range"),
        UniqueConstraint("source_idea_id", "target_idea_id", "relationship_type", name="uq_idea_rel_pair_type"),
        Index("ix_idea_relationships_source", "source_idea_id"),
        Index("ix_idea_relationships_target", "target_idea_id"),
    )

    source_idea_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
    )
    target_idea_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
    )
    relationship_type: Mapped[RelationshipType] = mapped_column(
        SQLEnum(RelationshipType, native_enum=False, create_constraint=True, length=32),
        nullable=False,
    )
    similarity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[UUID | None] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    source_idea: Mapped["Idea"] = relationship(
        "Idea", foreign_keys=[source_idea_id], back_populates="outgoing_relationships"
    )
    target_idea: Mapped["Idea"] = relationship(
        "Idea", foreign_keys=[target_idea_id], back_populates="incoming_relationships"
    )
