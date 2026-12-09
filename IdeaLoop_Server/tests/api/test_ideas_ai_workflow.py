"""API tests for Idea CRUD, AI evaluation & suggestions, comments, reviews, and workflow."""

import pytest

from app.ai.output_schemas import AIEvaluationOutput, AIImprovementOutput
from tests.conftest import auth_headers_for


@pytest.mark.asyncio
async def test_idea_crud_validation_pagination_and_ownership(
    client, regular_user, second_user, admin_user, superadmin_user
):
    # Validation error on too-short title/description
    bad_resp = await client.post(
        "/api/v1/ideas",
        headers=auth_headers_for(regular_user),
        json={
            "title": "Hi",
            "description": "Short",
            "department": "QA",
            "expected_impact": "None",
        },
    )
    assert bad_resp.status_code == 422
    assert bad_resp.json()["success"] is False

    # Create two ideas (idea1 as a draft first, idea2 submitted directly)
    r1 = await client.post(
        "/api/v1/ideas",
        headers=auth_headers_for(regular_user),
        json={
            "title": "Automated QA Environment Booking Bot",
            "description": "Build a Slack/Teams bot for booking QA environments automatically.",
            "department": "QA & Release Engineering",
            "expected_impact": "Save 5 engineering hours per sprint and stop test collisions.",
            "is_draft": True,
        },
    )
    assert r1.status_code == 201
    idea1 = r1.json()["data"]
    assert idea1["idea_code"].startswith("IDEA-")
    assert idea1["status"] == "DRAFT"

    r2 = await client.post(
        "/api/v1/ideas",
        headers=auth_headers_for(second_user),
        json={
            "title": "AI-Assisted Database Migration Reviewer",
            "description": "Analyze Alembic migrations in pull requests for locking DDL.",
            "department": "Backend Engineering",
            "expected_impact": "Prevent production database outages during releases.",
        },
    )
    assert r2.status_code == 201

    # Unauthorized editing by second_user on regular_user's idea
    unauth_edit = await client.put(
        f"/api/v1/ideas/{idea1['id']}",
        headers=auth_headers_for(second_user),
        json={"title": "Hijacked Idea Title"},
    )
    assert unauth_edit.status_code == 403

    # Owner can edit while DRAFT
    owner_edit = await client.put(
        f"/api/v1/ideas/{idea1['id']}",
        headers=auth_headers_for(regular_user),
        json={"title": "Automated QA Environment Booking Bot v2"},
    )
    assert owner_edit.status_code == 200
    assert owner_edit.json()["data"]["title"] == "Automated QA Environment Booking Bot v2"

    # Submit draft -> becomes SUBMITTED and read-only for owner
    submit_resp = await client.post(
        f"/api/v1/ideas/{idea1['id']}/submit",
        headers=auth_headers_for(regular_user),
    )
    assert submit_resp.status_code == 200
    assert submit_resp.json()["data"]["status"] == "SUBMITTED"

    edit_after_submit = await client.put(
        f"/api/v1/ideas/{idea1['id']}",
        headers=auth_headers_for(regular_user),
        json={"title": "Cannot edit after submit"},
    )
    assert edit_after_submit.status_code == 403

    # Pagination (superadmin sees all submitted ideas across users)
    page1 = await client.get(
        "/api/v1/ideas?page=1&page_size=1",
        headers=auth_headers_for(superadmin_user),
    )
    assert page1.status_code == 200
    assert len(page1.json()["data"]) == 1
    assert page1.json()["meta"]["total"] == 2
    assert page1.json()["meta"]["total_pages"] == 2
    assert page1.json()["meta"]["has_next"] is True

    # Approve idea via workflow -> owner can NO LONGER edit approved idea
    await client.post(
        f"/api/v1/ideas/{idea1['id']}/decision",
        headers=auth_headers_for(admin_user),
        json={"new_status": "APPROVED", "reason": "Strong productivity ROI"},
    )
    edit_after_approval = await client.put(
        f"/api/v1/ideas/{idea1['id']}",
        headers=auth_headers_for(regular_user),
        json={"title": "Trying to mutate approved idea"},
    )
    assert edit_after_approval.status_code == 403


@pytest.mark.asyncio
async def test_ai_evaluation_suggestions_comments_and_reviews(
    client, regular_user, second_user, admin_user, monkeypatch
):
    create_resp = await client.post(
        "/api/v1/ideas",
        headers=auth_headers_for(regular_user),
        json={
            "title": "App Idea - AI Unit Test Generation",
            "description": "Use AI to automatically write unit tests for old code modules.",
            "department": "Software Engineering",
            "expected_impact": "Increase unit test coverage and reduce regressions.",
        },
    )
    idea_id = create_resp.json()["data"]["id"]

    # Mock OpenAI structured JSON calls on OpenAIClientWrapper
    async def fake_generate_structured_json(self, *, response_model, **kwargs):
        if response_model is AIEvaluationOutput:
            return (
                AIEvaluationOutput(
                    feasibility_score=8.0,
                    business_impact_score=9.0,
                    cost_effort_score=7.0,
                    strategic_alignment_score=8.0,
                    feasibility_rationale="Feasible for targeted repositories.",
                    business_impact_rationale="Improves coverage of legacy modules.",
                    cost_effort_rationale="Low upfront integration effort.",
                    strategic_alignment_rationale="Aligns with code quality objectives.",
                    strengths=["Targets legacy tech debt"],
                    weaknesses=["Requires human verification"],
                    risks=["Generated tests may assert buggy existing behavior"],
                    missing_information=["Primary programming language scope"],
                ),
                "gpt-4o-mini",
            )
        if response_model is AIImprovementOutput:
            return (
                AIImprovementOutput(
                    mvp_recommendations=["Start with a single programming language (Python)"],
                    scope_reduction_suggestions=["Limit MVP to two legacy repositories"],
                    technical_improvements=["Run generated tests in CI sandbox before PR creation"],
                    potential_risks=["Flaky or tautological assertions"],
                    edge_cases=["Legacy code with global state or side effects"],
                    missing_requirements=["Target coverage threshold"],
                    success_metrics=["Code coverage delta (%)", "Human PR acceptance rate"],
                    suggested_implementation_approach="Build a CLI/GitHub Action prototype for one service.",
                ),
                "gpt-4o-mini",
            )
        raise AssertionError(f"Unexpected schema {response_model}")

    monkeypatch.setattr(
        "app.ai.orchestrator.AIOrchestrator.generate_structured_json",
        fake_generate_structured_json,
    )

    # Third-party regular user cannot trigger evaluation on someone else's idea
    unauth_eval = await client.post(
        f"/api/v1/ideas/{idea_id}/evaluate",
        headers=auth_headers_for(second_user),
    )
    assert unauth_eval.status_code == 403

    # Owner triggers evaluation
    eval_resp = await client.post(
        f"/api/v1/ideas/{idea_id}/evaluate",
        headers=auth_headers_for(regular_user),
    )
    assert eval_resp.status_code == 201
    eval_data = eval_resp.json()["data"]
    # 8*0.25 + 9*0.35 + 7*0.20 + 8*0.20 = 2.0 + 3.15 + 1.4 + 1.6 = 8.15 -> 81.5
    assert eval_data["overall_score"] == 81.5

    # Generate improvement suggestions
    sug_resp = await client.post(
        f"/api/v1/ideas/{idea_id}/suggestions/generate",
        headers=auth_headers_for(regular_user),
    )
    assert sug_resp.status_code == 201
    assert "Start with a single programming language (Python)" in sug_resp.json()["data"]["mvp_recommendations"]

    # Comments & formal reviews
    comment_resp = await client.post(
        f"/api/v1/ideas/{idea_id}/comments",
        headers=auth_headers_for(second_user),
        json={"comment": "We should include pytest coverage gates."},
    )
    assert comment_resp.status_code == 201

    review_forbidden = await client.post(
        f"/api/v1/ideas/{idea_id}/reviews",
        headers=auth_headers_for(regular_user),
        json={"recommendation": "APPROVE", "feedback": "Looks good to me!"},
    )
    assert review_forbidden.status_code == 403

    review_resp = await client.post(
        f"/api/v1/ideas/{idea_id}/reviews",
        headers=auth_headers_for(admin_user),
        json={"recommendation": "APPROVE", "feedback": "Strong pilot candidate for Q2."},
    )
    assert review_resp.status_code == 201
