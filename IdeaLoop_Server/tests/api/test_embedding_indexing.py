"""Submitted ideas must get an embedding so other users' duplicate checks can match them."""

from uuid import UUID

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.ai.client import OpenAIClientWrapper
from app.models.idea import Idea
from app.repositories.idea_repository import IdeaRepository
from app.services.embedding_service import index_idea_embedding
from app.utils.enums import IdeaStatus, Role
from tests.conftest import auth_headers_for, create_test_user

IDEA_BODY = {
    "title": "Teams Chatbot for Team Leave Tracking",
    "description": "Chatbot in Teams showing teammates' leaves and work-from-home days.",
    "department": "Software Engineering",
    "expected_impact": "Fewer scheduling conflicts.",
}


@pytest.mark.asyncio
async def test_submitting_queues_embedding_but_saving_draft_does_not(
    client, db_session, scheduled_embedding_ids
):
    user = await create_test_user(
        db_session, email="indexer@example.com", full_name="Indexer", role=Role.USER
    )
    headers = auth_headers_for(user)

    submitted = await client.post("/api/v1/ideas", headers=headers, json=IDEA_BODY)
    assert submitted.status_code == 201
    assert scheduled_embedding_ids == [UUID(submitted.json()["data"]["id"])]

    draft = await client.post("/api/v1/ideas", headers=headers, json={**IDEA_BODY, "is_draft": True})
    assert draft.status_code == 201
    assert len(scheduled_embedding_ids) == 1

    draft_id = draft.json()["data"]["id"]
    submit = await client.post(f"/api/v1/ideas/{draft_id}/submit", headers=headers)
    assert submit.status_code == 200
    assert scheduled_embedding_ids[-1] == UUID(draft_id)


@pytest.mark.asyncio
async def test_index_idea_embedding_stores_vector_for_submitted_idea_only(
    db_engine, db_session, monkeypatch
):
    user = await create_test_user(
        db_session, email="vec@example.com", full_name="Vec", role=Role.USER
    )
    submitted = Idea(
        idea_code="IDEA-901", title="Leave bot", department="QA", description="x" * 40,
        expected_impact="Less coordination.", status=IdeaStatus.SUBMITTED, submitted_by=user.id,
    )
    draft = Idea(
        idea_code="IDEA-902", title="Draft bot", department="QA", description="y" * 40,
        expected_impact="Less coordination.", status=IdeaStatus.DRAFT, submitted_by=user.id,
    )
    db_session.add_all([submitted, draft])
    await db_session.commit()

    async def fake_embedding(self, text: str, *, model=None):
        return [0.1, 0.2, 0.3, 0.4], "test:embed"

    async def fake_for_session(cls, session):
        return cls()

    monkeypatch.setattr(OpenAIClientWrapper, "create_embedding", fake_embedding)
    monkeypatch.setattr(OpenAIClientWrapper, "for_session", classmethod(fake_for_session))

    factory = async_sessionmaker(bind=db_engine, class_=AsyncSession, expire_on_commit=False)
    assert await index_idea_embedding(submitted.id, session_factory=factory) is True
    assert await index_idea_embedding(draft.id, session_factory=factory) is False

    repo = IdeaRepository(db_session)
    stored = await repo.get_embedding(submitted.id)
    assert stored is not None and list(stored.embedding) == pytest.approx([0.1, 0.2, 0.3, 0.4])
    assert await repo.get_embedding(draft.id) is None
