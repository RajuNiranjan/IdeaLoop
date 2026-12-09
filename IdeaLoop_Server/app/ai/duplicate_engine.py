"""AI Duplicate & Overlap Explanation Engine."""

from app.ai.client import OpenAIClientWrapper
from app.ai.output_schemas import AIDuplicateExplanationOutput
from app.ai.prompts.duplicate_explanation import (
    DUPLICATE_SYSTEM_PROMPT,
    build_duplicate_user_prompt,
)


class DuplicateEngine:
    def __init__(self, client: OpenAIClientWrapper | None = None) -> None:
        self.client = client or OpenAIClientWrapper()

    async def explain_overlap(
        self,
        *,
        source_title: str,
        source_department: str,
        source_description: str,
        source_impact: str,
        candidate_title: str,
        candidate_department: str,
        candidate_description: str,
        candidate_impact: str,
        similarity_score: float,
        model: str | None = None,
    ) -> AIDuplicateExplanationOutput:
        user_prompt = build_duplicate_user_prompt(
            source_title=source_title,
            source_department=source_department,
            source_description=source_description,
            source_impact=source_impact,
            candidate_title=candidate_title,
            candidate_department=candidate_department,
            candidate_description=candidate_description,
            candidate_impact=candidate_impact,
            similarity_score=similarity_score,
        )
        validated, _model_used = await self.client.generate_structured_json(
            system_prompt=DUPLICATE_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=AIDuplicateExplanationOutput,
            model=model,
        )
        return validated
