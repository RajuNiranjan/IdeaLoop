"""AI Improvement Suggestion Engine."""

from dataclasses import dataclass

from app.ai.client import OpenAIClientWrapper
from app.ai.output_schemas import AIImprovementOutput
from app.ai.prompts.improvement import (
    IMPROVEMENT_PROMPT_VERSION,
    IMPROVEMENT_SYSTEM_PROMPT,
    build_improvement_user_prompt,
)


@dataclass(frozen=True)
class ImprovementResult:
    output: AIImprovementOutput
    model_used: str
    prompt_version: str


class ImprovementEngine:
    def __init__(self, client: OpenAIClientWrapper | None = None) -> None:
        self.client = client or OpenAIClientWrapper()

    async def generate_suggestions(
        self,
        *,
        idea_code: str,
        title: str,
        department: str,
        description: str,
        expected_impact: str,
        model: str | None = None,
    ) -> ImprovementResult:
        user_prompt = build_improvement_user_prompt(
            idea_code=idea_code,
            title=title,
            department=department,
            description=description,
            expected_impact=expected_impact,
        )
        validated, model_used = await self.client.generate_structured_json(
            system_prompt=IMPROVEMENT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=AIImprovementOutput,
            model=model,
        )
        return ImprovementResult(
            output=validated,
            model_used=model_used,
            prompt_version=IMPROVEMENT_PROMPT_VERSION,
        )
