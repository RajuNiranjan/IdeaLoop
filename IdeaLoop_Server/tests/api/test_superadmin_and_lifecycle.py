"""Tests for Super Admin multi-AI orchestration, SSO toggles, private drafts, and immutable submitted ideas."""

import pytest
from sqlalchemy import select

from app.ai.orchestrator import AIOrchestrator, ResolvedProvider
from app.ai.output_schemas import AIImprovementOutput
from app.models.ai_execution_log import AIExecutionLog
from app.utils.enums import Role
from tests.conftest import auth_headers_for, create_test_user


@pytest.mark.asyncio
async def test_draft_privacy_and_submitted_idea_immutability(client, db_session):
    owner = await create_test_user(
        db_session, email="owner@example.com", full_name="Owner User", role=Role.USER
    )
    other_user = await create_test_user(
        db_session, email="other@example.com", full_name="Other User", role=Role.USER
    )
    admin = await create_test_user(
        db_session, email="admin@example.com", full_name="Admin User", role=Role.ADMIN
    )
    superadmin = await create_test_user(
        db_session, email="sa_view@example.com", full_name="Super Admin", role=Role.SUPERADMIN
    )

    # 1. Owner creates a private draft
    create_resp = await client.post(
        "/api/v1/ideas",
        headers=auth_headers_for(owner),
        json={
            "title": "Private Draft Idea",
            "description": "This is a detailed private draft idea description for testing.",
            "department": "Engineering",
            "expected_impact": "Saves 10 hours per sprint.",
            "is_draft": True,
        },
    )
    assert create_resp.status_code == 201
    draft_data = create_resp.json()["data"]
    draft_id = draft_data["id"]
    assert draft_data["status"] == "DRAFT"
    assert draft_data["submitted_at"] is None

    # 2. Other user AND Admin cannot view owner's private draft
    assert (
        await client.get(f"/api/v1/ideas/{draft_id}", headers=auth_headers_for(other_user))
    ).status_code == 403
    assert (
        await client.get(f"/api/v1/ideas/{draft_id}", headers=auth_headers_for(admin))
    ).status_code == 403

    # 3. Owner can edit their own draft
    edit_resp = await client.put(
        f"/api/v1/ideas/{draft_id}",
        headers=auth_headers_for(owner),
        json={"title": "Updated Private Draft Idea"},
    )
    assert edit_resp.status_code == 200
    assert edit_resp.json()["data"]["title"] == "Updated Private Draft Idea"

    # 4. Owner submits the draft -> becomes SUBMITTED and read-only
    submit_resp = await client.post(
        f"/api/v1/ideas/{draft_id}/submit",
        headers=auth_headers_for(owner),
    )
    assert submit_resp.status_code == 200
    submitted_data = submit_resp.json()["data"]
    assert submitted_data["status"] == "SUBMITTED"
    assert submitted_data["submitted_at"] is not None

    # 5. Owner CANNOT edit or delete submitted idea
    edit_after = await client.put(
        f"/api/v1/ideas/{draft_id}",
        headers=auth_headers_for(owner),
        json={"title": "Attempted Post-Submit Edit"},
    )
    assert edit_after.status_code == 403

    delete_after = await client.delete(
        f"/api/v1/ideas/{draft_id}",
        headers=auth_headers_for(owner),
    )
    assert delete_after.status_code == 403

    # 6. Other regular user still cannot see owner's unshared submitted idea
    assert (
        await client.get(f"/api/v1/ideas/{draft_id}", headers=auth_headers_for(other_user))
    ).status_code == 403
    other_list = await client.get("/api/v1/ideas", headers=auth_headers_for(other_user))
    assert other_list.status_code == 200
    assert all(item["id"] != draft_id for item in other_list.json()["data"])

    # 7. Unassigned ADMIN cannot view all users' ideas; only SUPERADMIN can view all submitted ideas
    assert (
        await client.get(f"/api/v1/ideas/{draft_id}", headers=auth_headers_for(admin))
    ).status_code == 403
    assert (
        await client.get(f"/api/v1/ideas/{draft_id}", headers=auth_headers_for(superadmin))
    ).status_code == 200

    # 8. SUPERADMIN cannot modify user-submitted idea content, but CAN delete it (ADMIN cannot delete)
    assert (
        await client.put(
            f"/api/v1/ideas/{draft_id}",
            headers=auth_headers_for(superadmin),
            json={"title": "SuperAdmin Cannot Modify"},
        )
    ).status_code == 403
    assert (
        await client.delete(f"/api/v1/ideas/{draft_id}", headers=auth_headers_for(admin))
    ).status_code == 403
    assert (
        await client.delete(f"/api/v1/ideas/{draft_id}", headers=auth_headers_for(superadmin))
    ).status_code == 200


@pytest.mark.asyncio
async def test_superadmin_sso_toggles_and_enforcement(client, db_session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-google-client")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "test-google-secret")
    monkeypatch.setattr(settings, "MICROSOFT_CLIENT_ID", "test-ms-client")
    monkeypatch.setattr(settings, "MICROSOFT_CLIENT_SECRET", "test-ms-secret")

    regular = await create_test_user(
        db_session, email="reg@example.com", full_name="Regular User", role=Role.USER
    )
    admin = await create_test_user(
        db_session, email="adm@example.com", full_name="Admin User", role=Role.ADMIN
    )
    superadmin = await create_test_user(
        db_session, email="sa@example.com", full_name="Super Admin", role=Role.SUPERADMIN
    )

    # Non-superadmins cannot access SSO config
    assert (
        await client.get("/api/v1/admin/sso-config", headers=auth_headers_for(regular))
    ).status_code == 403
    assert (
        await client.get("/api/v1/admin/sso-config", headers=auth_headers_for(admin))
    ).status_code == 403

    # Superadmin disables Google SSO
    upd = await client.put(
        "/api/v1/admin/sso-config",
        headers=auth_headers_for(superadmin),
        json={"google_enabled": False, "microsoft_enabled": True},
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["google_enabled"] is False
    assert upd.json()["data"]["microsoft_enabled"] is True

    # Public providers endpoint reflects the toggle without exposing secrets
    pub = await client.get("/api/v1/auth/providers")
    assert pub.status_code == 200
    pub_data = pub.json()["data"]
    assert pub_data["google_enabled"] is False
    assert pub_data["providers"]["google"]["available"] is False
    assert pub_data["providers"]["microsoft"]["available"] is True
    assert "test-google-secret" not in pub.text

    # Attempting Google login while disabled is blocked
    google_login = await client.get("/api/v1/auth/google/login?redirect=false")
    assert google_login.status_code == 403


@pytest.mark.asyncio
async def test_superadmin_ai_providers_and_orchestrator_fallback(client, db_session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-secret-openai-value")
    monkeypatch.setattr(settings, "OPENAI_BASE_URL", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "gm-secret-gemini-value")

    superadmin = await create_test_user(
        db_session, email="sa2@example.com", full_name="Super Admin 2", role=Role.SUPERADMIN
    )

    # Superadmin lists AI providers -> never exposes API keys
    resp = await client.get("/api/v1/admin/ai-providers", headers=auth_headers_for(superadmin))
    assert resp.status_code == 200
    assert "sk-secret-openai-value" not in resp.text
    assert "gm-secret-gemini-value" not in resp.text
    providers_by_id = {p["id"]: p for p in resp.json()["data"]["providers"]}
    assert providers_by_id["openai"]["has_api_key"] is True
    assert providers_by_id["gemini"]["has_api_key"] is True
    assert providers_by_id["anthropic"]["has_api_key"] is False

    # Update provider toggles & strategy
    upd = await client.put(
        "/api/v1/admin/ai-providers",
        headers=auth_headers_for(superadmin),
        json={
            "auto_ai_on_submit": True,
            "orchestration_strategy": "fallback",
            "providers": {
                "openai": {"enabled": True, "priority": 1},
                "gemini": {"enabled": True, "priority": 2},
            },
        },
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["auto_ai_on_submit"] is True
    assert upd.json()["data"]["orchestration_strategy"] == "fallback"

    # Test orchestrator fallback when primary fails and secondary succeeds
    p1 = ResolvedProvider(
        id="openai",
        label="OpenAI",
        enabled=True,
        has_api_key=True,
        priority=1,
        model="gpt-4o-mini",
        embedding_model="text-embedding-3-small",
        base_url="https://api.openai.com/v1",
        supports_embeddings=True,
        _api_key="sk-test",
    )
    p2 = ResolvedProvider(
        id="gemini",
        label="Google Gemini",
        enabled=True,
        has_api_key=True,
        priority=2,
        model="gemini-2.5-flash",
        embedding_model="gemini-embedding-001",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        supports_embeddings=True,
        _api_key="gm-test",
    )
    orchestrator = AIOrchestrator(providers=[p1, p2], strategy="fallback", session=db_session)

    async def fake_call(*, provider, **kwargs):
        if provider.id == "openai":
            raise TimeoutError("Simulated timeout")
        return (
            '{"mvp_recommendations": ["Build MVP"], "scope_reduction_suggestions": [], "technical_improvements": ["Use queue"], "potential_risks": [], "edge_cases": [], "missing_requirements": [], "success_metrics": ["Reduce latency by 30%"], "suggested_implementation_approach": "Clear statement with enough detail for implementation."}',
            120,
        )

    async def fake_openai_json(*, provider, **kwargs):
        if provider.id == "openai":
            import httpx

            raise httpx.ReadTimeout("Simulated timeout")
        return await fake_call(provider=provider, **kwargs)

    monkeypatch.setattr(orchestrator, "_call_openai_compatible_json", fake_openai_json)

    output, model_used = await orchestrator.generate_structured_json(
        system_prompt="sys",
        user_prompt="usr",
        response_model=AIImprovementOutput,
        operation="suggestions",
    )
    await db_session.commit()

    assert model_used == "gemini:gemini-2.5-flash"
    assert output.suggested_implementation_approach.startswith("Clear statement")

    logs = (await db_session.execute(select(AIExecutionLog))).scalars().all()
    assert len(logs) == 2
    statuses = {log.provider: log.status for log in logs}
    assert statuses["openai"] == "TIMEOUT"
    assert statuses["gemini"] == "FALLBACK_SUCCESS"


@pytest.mark.asyncio
async def test_pre_submit_duplicate_check(client, db_session, monkeypatch):
    from app.ai.orchestrator import AIOrchestrator
    from app.ai.output_schemas import AIDuplicateExplanationOutput
    from app.core.config import settings
    from app.models.idea_embedding import IdeaEmbedding

    user = await create_test_user(
        db_session, email="dupuser@example.com", full_name="Dup User", role=Role.USER
    )
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-key")

    # Create an existing submitted idea and seed its embedding
    r1 = await client.post(
        "/api/v1/ideas",
        headers=auth_headers_for(user),
        json={
            "title": "Automated QA Environment Booking Bot",
            "description": "Slack bot to reserve shared QA environments and prevent test collisions.",
            "department": "QA",
            "expected_impact": "Saves 5 engineering hours per sprint.",
        },
    )
    assert r1.status_code == 201
    existing_id = r1.json()["data"]["id"]

    from uuid import UUID

    db_session.add(
        IdeaEmbedding(
            idea_id=UUID(existing_id),
            embedding=[0.9, 0.4, 0.1, 0.0],
            content_hash="hash-1",
            embedding_model="text-embedding-3-small",
        )
    )
    await db_session.commit()

    async def fake_embedding(self, text: str, *, model=None):
        return [0.89, 0.42, 0.1, 0.0], "openai:text-embedding-3-small"

    async def fake_json(self, *, response_model, **kwargs):
        if response_model is AIDuplicateExplanationOutput:
            return (
                AIDuplicateExplanationOutput(
                    overlap_summary="Both proposals automate shared QA environment booking.",
                    shared_capabilities=["Slot reservation"],
                    key_differences=["Teams vs Slack"],
                    is_likely_duplicate=True,
                ),
                "openai:gpt-4o-mini",
            )
        raise AssertionError("Unexpected schema")

    monkeypatch.setattr(AIOrchestrator, "create_embedding", fake_embedding)
    monkeypatch.setattr(AIOrchestrator, "generate_structured_json", fake_json)

    check_resp = await client.post(
        "/api/v1/ideas/check-duplicates",
        headers=auth_headers_for(user),
        json={
            "title": "Shared QA Server Scheduler Bot",
            "description": "Bot to book shared QA servers and avoid test collisions.",
            "department": "QA",
            "expected_impact": "Reduce collisions.",
        },
    )
    assert check_resp.status_code == 200
    data = check_resp.json()["data"]
    assert data["has_potential_duplicates"] is True
    assert len(data["matches"]) == 1
    assert data["matches"][0]["idea_id"] == existing_id
    assert "automate shared QA environment booking" in data["matches"][0]["overlap_explanation"]


@pytest.mark.asyncio
async def test_pre_submit_duplicate_check_finds_other_users_private_ideas(
    client, db_session, monkeypatch
):
    """A user's pre-submit check must flag a colleague's private idea without revealing it."""
    from uuid import UUID

    from app.core.config import settings
    from app.models.idea_embedding import IdeaEmbedding

    author = await create_test_user(
        db_session, email="author@example.com", full_name="Author", role=Role.ADMIN
    )
    checker = await create_test_user(
        db_session, email="checker@example.com", full_name="Checker", role=Role.USER
    )
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-key")

    r1 = await client.post(
        "/api/v1/ideas",
        headers=auth_headers_for(author),
        json={
            "title": "Teams Chatbot for Team Leave Tracking",
            "description": "Chatbot in Teams showing teammates' leaves and work-from-home days.",
            "department": "Software Engineering",
            "expected_impact": "Fewer scheduling conflicts.",
        },
    )
    assert r1.status_code == 201
    private_id = r1.json()["data"]["id"]
    db_session.add(
        IdeaEmbedding(
            idea_id=UUID(private_id),
            embedding=[0.9, 0.4, 0.1, 0.0],
            content_hash="hash-private",
            embedding_model="text-embedding-3-small",
        )
    )
    await db_session.commit()

    async def fake_embedding(self, text: str, *, model=None):
        return [0.89, 0.42, 0.1, 0.0], "openai:text-embedding-3-small"

    async def fake_json(self, *, response_model, **kwargs):
        raise AssertionError("A private idea's content must not be sent for an overlap explanation")

    monkeypatch.setattr(AIOrchestrator, "create_embedding", fake_embedding)
    monkeypatch.setattr(AIOrchestrator, "generate_structured_json", fake_json)

    check_resp = await client.post(
        "/api/v1/ideas/check-duplicates",
        headers=auth_headers_for(checker),
        json={
            "title": "Team Availability and Leave Tracking",
            "description": "A Teams bot so I can see which teammates are on leave or WFH.",
            "department": "QA",
        },
    )
    assert check_resp.status_code == 200
    data = check_resp.json()["data"]
    assert data["has_potential_duplicates"] is True
    assert len(data["matches"]) == 1
    match = data["matches"][0]
    assert match["idea_id"] == private_id
    assert match["can_view"] is False
    assert "Leave Tracking" not in match["title"]
    assert "leaves" not in (match["overlap_explanation"] or "")
