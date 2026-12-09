"""Unit tests for AI engines, structured validation, weighted score calculation, and duplicate detection."""

import pytest

from app.ai.client import OpenAIClientWrapper
from app.ai.evaluation_engine import EvaluationEngine, calculate_weighted_overall_score
from app.ai.output_schemas import AIDuplicateExplanationOutput, AIEvaluationOutput, AIImprovementOutput
from app.core.exceptions import BadRequestError
from app.services.duplicate_service import DuplicateService
from app.services.idea_service import IdeaService
from app.schemas.idea import IdeaCreate


def test_openai_client_empty_base_url_defaults_to_https(monkeypatch):
    monkeypatch.setenv("OPENAI_BASE_URL", "")
    wrapper = OpenAIClientWrapper(api_key="test-key", base_url="")
    client = wrapper._get_client()
    assert str(client.base_url).startswith("https://api.openai.com/v1")


def test_weighted_overall_score_calculation():
    score = calculate_weighted_overall_score(
        feasibility=8.0,        # * 0.25 = 2.0
        business_impact=9.0,    # * 0.35 = 3.15
        cost_effort=7.0,        # * 0.20 = 1.40
        strategic_alignment=8.5 # * 0.20 = 1.70
    )
    # Sum = 8.25 -> * 10 = 82.5
    assert score == 82.5


@pytest.mark.asyncio
async def test_evaluation_engine_rejects_malformed_ai_response():
    class MalformedClient(OpenAIClientWrapper):
        async def generate_structured_json(self, **kwargs):  # type: ignore[override]
            raise BadRequestError("AI response failed structured validation and was rejected safely.")

    engine = EvaluationEngine(client=MalformedClient(api_key="test"))
    with pytest.raises(BadRequestError, match="structured validation"):
        await engine.evaluate(
            idea_code="IDEA-001",
            title="Test Idea",
            department="Engineering",
            description="A sufficiently long description for testing validation.",
            expected_impact="Saves 5 hours weekly.",
        )


@pytest.mark.asyncio
async def test_duplicate_matching_with_mocked_embeddings(db_session, regular_user, monkeypatch):
    idea_service = IdeaService(db_session)
    idea1 = await idea_service.create_idea(
        payload=IdeaCreate(
            title="Automated QA Environment Booking Bot",
            description="Bot to reserve shared QA environments and prevent test collisions.",
            department="QA",
            expected_impact="Save 5 hours per sprint.",
        ),
        submitter=regular_user,
    )
    idea2 = await idea_service.create_idea(
        payload=IdeaCreate(
            title="Shared Staging Server Scheduler in Teams",
            description="Teams bot to book staging server slots and avoid deployment collisions.",
            department="DevOps",
            expected_impact="Reduce staging collisions by 30%.",
        ),
        submitter=regular_user,
    )

    class MockAIClient(OpenAIClientWrapper):
        async def create_embedding(self, text: str, *, model=None):  # type: ignore[override]
            # Nearly identical normalized 4-dim vectors (stored as JSON in SQLite tests)
            if "Booking Bot" in text:
                return [0.9, 0.4, 0.1, 0.0], "text-embedding-3-small"
            return [0.89, 0.42, 0.1, 0.0], "text-embedding-3-small"

        async def generate_structured_json(self, *, response_model, **kwargs):  # type: ignore[override]
            if response_model is AIDuplicateExplanationOutput:
                return (
                    AIDuplicateExplanationOutput(
                        overlap_summary="Both ideas solve shared environment reservation conflicts via chat bots.",
                        shared_capabilities=["Environment slot booking", "Conflict alerts"],
                        key_differences=["QA bot vs Teams staging scheduler"],
                        is_likely_duplicate=True,
                    ),
                    "gpt-4o-mini",
                )
            raise AssertionError("Unexpected model")

    from app.core.config import settings

    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-mock-key")
    dup_service = DuplicateService(db_session, ai_client=MockAIClient(api_key="test-mock-key"))

    # Pre-seed embedding for idea1, then run detect_duplicates on idea2
    await dup_service.embedding_service.ensure_idea_embedding(idea1)
    await db_session.commit()

    result = await dup_service.detect_duplicates(idea_id=idea2.id, actor=regular_user)
    assert len(result.matches) == 1
    assert result.matches[0].idea_code == idea1.idea_code
    assert result.matches[0].classification == "POTENTIAL_DUPLICATE"
    assert "reservation conflicts" in (result.matches[0].overlap_explanation or "")
    assert len(result.existing_relationships) == 1
