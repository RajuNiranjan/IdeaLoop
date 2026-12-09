"""pgvector embedding storage for ideas."""

from typing import TYPE_CHECKING
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import settings
from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.idea import Idea


class IdeaEmbedding(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "idea_embeddings"

    idea_id: Mapped[UUID] = mapped_column(
        GUID,
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    embedding: Mapped[list[float]] = mapped_column(
        Vector(settings.OPENAI_EMBEDDING_DIMENSIONS).with_variant(JSON(), "sqlite"),
        nullable=False,
    )
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(100), nullable=False)

    idea: Mapped["Idea"] = relationship("Idea", back_populates="embedding_record")
