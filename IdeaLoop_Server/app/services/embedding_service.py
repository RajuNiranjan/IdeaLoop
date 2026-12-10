"""Embedding generation and pgvector persistence service."""

import hashlib
from collections.abc import Callable
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import OpenAIClientWrapper
from app.core.logging import get_logger
from app.database.session import AsyncSessionLocal
from app.models.idea import Idea
from app.models.idea_embedding import IdeaEmbedding
from app.repositories.idea_repository import IdeaRepository
from app.services.admin_service import get_runtime_ai_settings
from app.utils.enums import IdeaStatus

logger = get_logger(__name__)


class EmbeddingService:
    def __init__(
        self,
        session: AsyncSession,
        ai_client: OpenAIClientWrapper | None = None,
    ) -> None:
        self.session = session
        self.idea_repo = IdeaRepository(session)
        self._custom_ai_client = ai_client

    @staticmethod
    def build_embedding_text(idea: Idea) -> str:
        return (
            f"Title: {idea.title}\n"
            f"Department: {idea.department}\n"
            f"Description: {idea.description}\n"
            f"Expected Impact: {idea.expected_impact}"
        )

    @staticmethod
    def compute_content_hash(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    async def ensure_idea_embedding(self, idea: Idea) -> IdeaEmbedding:
        """Generate and store embedding if missing or if idea text has changed."""
        text = self.build_embedding_text(idea)
        content_hash = self.compute_content_hash(text)

        existing = await self.idea_repo.get_embedding(idea.id)
        if existing is not None and existing.content_hash == content_hash:
            return existing

        ai_client = self._custom_ai_client or await OpenAIClientWrapper.for_session(self.session)
        vector, model_used = await ai_client.create_embedding(text)
        record = await self.idea_repo.upsert_embedding(
            idea_id=idea.id,
            embedding=vector,
            content_hash=content_hash,
            embedding_model=model_used,
        )
        await self.session.flush()
        return record


async def index_idea_embedding(
    idea_id: UUID,
    *,
    session_factory: Callable[[], AsyncSession] = AsyncSessionLocal,
) -> bool:
    """Store a submitted idea's embedding so duplicate checks can match it.

    Scheduled as a background task whenever an idea is submitted or edited, whether or
    not the optional auto-AI pipeline is on: similarity search only sees ideas that have
    an embedding. Errors are logged rather than raised, because the idea itself is
    already saved; a later duplicate scan of the idea creates the embedding instead.
    Returns True when the idea has an up-to-date embedding afterwards.
    """
    async with session_factory() as session:
        try:
            cfg = await get_runtime_ai_settings(session)
            if not cfg.get("ai_enabled", True):
                return False
            idea = await IdeaRepository(session).get_by_id(idea_id)
            if idea is None or idea.is_deleted or idea.status == IdeaStatus.DRAFT:
                return False
            await EmbeddingService(session).ensure_idea_embedding(idea)
            await session.commit()
            return True
        except Exception as exc:
            await session.rollback()
            logger.warning(
                "Could not store idea embedding",
                extra={"extra_fields": {"idea_id": str(idea_id), "error": str(exc)}},
            )
            return False
