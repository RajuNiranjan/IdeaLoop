"""Embedding generation and pgvector persistence service."""

import hashlib

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import OpenAIClientWrapper
from app.models.idea import Idea
from app.models.idea_embedding import IdeaEmbedding
from app.repositories.idea_repository import IdeaRepository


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
