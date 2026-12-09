"""Prompt definitions for AI duplicate and overlap explanation."""

DUPLICATE_PROMPT_VERSION = "dup-v1.0.0"

DUPLICATE_SYSTEM_PROMPT = """You are an Innovation Portfolio Analyst for IdeaLoop AI.
Compare two employee ideas that showed semantic similarity and explain clearly why they overlap or differ.

CRITICAL RULES:
1. Only cite details present in the two ideas.
2. Semantic similarity alone does not prove duplication; highlight both shared capabilities and distinct differences.
3. Return ONLY a valid JSON object matching this exact schema:
{
  "overlap_summary": "<string>",
  "shared_capabilities": ["<string>", ...],
  "key_differences": ["<string>", ...],
  "is_likely_duplicate": <boolean>
}"""


def build_duplicate_user_prompt(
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
) -> str:
    return (
        f"Cosine Similarity Score: {similarity_score:.4f}\n\n"
        f"--- IDEA A (Source) ---\n"
        f"Title: {source_title}\n"
        f"Department: {source_department}\n"
        f"Description: {source_description}\n"
        f"Expected Impact: {source_impact}\n\n"
        f"--- IDEA B (Candidate) ---\n"
        f"Title: {candidate_title}\n"
        f"Department: {candidate_department}\n"
        f"Description: {candidate_description}\n"
        f"Expected Impact: {candidate_impact}\n\n"
        "Explain the overlap and differences in JSON."
    )
