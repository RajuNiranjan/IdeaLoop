"""AI Evaluation Engine with backend-enforced weighted scoring."""

from dataclasses import dataclass

from app.ai.client import OpenAIClientWrapper
from app.ai.output_schemas import AIEvaluationOutput
from app.ai.prompts.evaluation import (
    EVALUATION_PROMPT_VERSION,
    EVALUATION_SYSTEM_PROMPT,
    build_evaluation_user_prompt,
)
from app.core.config import settings


@dataclass(frozen=True)
class EvaluationResult:
    output: AIEvaluationOutput
    overall_score: float
    weights_used: dict[str, float]
    model_used: str
    prompt_version: str


def calculate_weighted_overall_score(
    *,
    feasibility: float,
    business_impact: float,
    cost_effort: float,
    strategic_alignment: float,
    innovation: float = 0.0,
    weights: dict[str, float] | None = None,
) -> float:
    """Compute weighted overall score out of 100 purely in backend Python code."""
    w = weights or settings.evaluation_weights
    weighted_0_to_10 = (
        feasibility * w["feasibility"]
        + business_impact * w["business_impact"]
        + cost_effort * w["cost_effort"]
        + strategic_alignment * w["strategic_alignment"]
        + innovation * w.get("innovation", 0.0)
    )
    return round(weighted_0_to_10 * 10.0, 2)


class EvaluationEngine:
    def __init__(self, client: OpenAIClientWrapper | None = None) -> None:
        self.client = client or OpenAIClientWrapper()

    async def evaluate(
        self,
        *,
        idea_code: str,
        title: str,
        department: str,
        description: str,
        expected_impact: str,
        model: str | None = None,
        weights: dict[str, float] | None = None,
    ) -> EvaluationResult:
        user_prompt = build_evaluation_user_prompt(
            idea_code=idea_code,
            title=title,
            department=department,
            description=description,
            expected_impact=expected_impact,
        )
        validated, model_used = await self.client.generate_structured_json(
            system_prompt=EVALUATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=AIEvaluationOutput,
            model=model,
        )
        used_weights = weights or settings.evaluation_weights
        overall = calculate_weighted_overall_score(
            feasibility=validated.feasibility_score,
            business_impact=validated.business_impact_score,
            cost_effort=validated.cost_effort_score,
            strategic_alignment=validated.strategic_alignment_score,
            innovation=validated.innovation_score,
            weights=used_weights,
        )
        return EvaluationResult(
            output=validated,
            overall_score=overall,
            weights_used=used_weights,
            model_used=model_used,
            prompt_version=EVALUATION_PROMPT_VERSION,
        )
