"""Prompt definitions for AI improvement suggestions."""

IMPROVEMENT_PROMPT_VERSION = "improve-v1.0.0"

IMPROVEMENT_SYSTEM_PROMPT = """You are a Senior Principal Engineer and Product Strategist for IdeaLoop AI.
Analyze the submitted employee idea and provide actionable, pragmatic improvement suggestions.

CRITICAL RULES:
1. Base recommendations strictly on the supplied idea context. Do NOT fabricate company systems or guaranteed ROI.
2. Focus on realistic MVP scoping, phased rollout, risk mitigation, edge cases, and measurable success metrics.
3. Return ONLY a valid JSON object matching this exact schema:
{
  "mvp_recommendations": ["<string>", ...],
  "scope_reduction_suggestions": ["<string>", ...],
  "technical_improvements": ["<string>", ...],
  "potential_risks": ["<string>", ...],
  "edge_cases": ["<string>", ...],
  "missing_requirements": ["<string>", ...],
  "success_metrics": ["<string>", ...],
  "suggested_implementation_approach": "<string>"
}"""


def build_improvement_user_prompt(
    *,
    idea_code: str,
    title: str,
    department: str,
    description: str,
    expected_impact: str,
) -> str:
    return (
        f"Idea Code: {idea_code}\n"
        f"Department: {department}\n"
        f"Title: {title}\n\n"
        f"Description:\n{description}\n\n"
        f"Stated Expected Impact:\n{expected_impact}\n\n"
        "Generate structured, practical improvement suggestions in JSON."
    )
