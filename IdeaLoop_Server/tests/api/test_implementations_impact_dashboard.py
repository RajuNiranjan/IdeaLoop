"""API tests for implementation projects, milestones, business impact, and dashboard analytics."""

import pytest

from tests.conftest import auth_headers_for


@pytest.mark.asyncio
async def test_implementation_impact_and_dashboard_aggregations(
    client, regular_user, admin_user, superadmin_user
):
    # 1. Submit two ideas
    idea_a = (
        await client.post(
            "/api/v1/ideas",
            headers=auth_headers_for(regular_user),
            json={
                "title": "Automated PII Masking for Lower Environments",
                "description": "Mask production snapshots automatically before cloning to QA.",
                "department": "Security & Data Engineering",
                "expected_impact": "Eliminate manual sanitization and ensure SOC2 compliance.",
            },
        )
    ).json()["data"]

    idea_b = (
        await client.post(
            "/api/v1/ideas",
            headers=auth_headers_for(regular_user),
            json={
                "title": "Free Coffee Machine on 3rd Floor",
                "description": "Add a second coffee machine on the 3rd floor pantry.",
                "department": "Workplace & Facilities",
                "expected_impact": "Improve daily team comfort.",
            },
        )
    ).json()["data"]

    # Approve idea A, reject idea B
    await client.post(
        f"/api/v1/ideas/{idea_a['id']}/decision",
        headers=auth_headers_for(admin_user),
        json={"new_status": "APPROVED", "reason": "High security compliance priority"},
    )
    await client.post(
        f"/api/v1/ideas/{idea_b['id']}/decision",
        headers=auth_headers_for(admin_user),
        json={"new_status": "REJECTED", "reason": "Out of innovation software scope"},
    )

    # 2. Create implementation project for approved idea A
    impl_resp = await client.post(
        "/api/v1/implementations",
        headers=auth_headers_for(admin_user),
        json={
            "idea_id": idea_a["id"],
            "owner_id": admin_user.id if isinstance(admin_user.id, str) else str(admin_user.id),
            "title": "PII Masking Automation Rollout",
            "description": "Deploy automated PII masking pipeline for staging & QA clones.",
        },
    )
    assert impl_resp.status_code == 201
    project = impl_resp.json()["data"]

    # Duplicate implementation project for same idea rejected
    dup_impl = await client.post(
        "/api/v1/implementations",
        headers=auth_headers_for(admin_user),
        json={
            "idea_id": idea_a["id"],
            "owner_id": str(admin_user.id),
            "title": "Duplicate Project",
            "description": "Should fail due to unique constraint.",
        },
    )
    assert dup_impl.status_code == 409

    # 3. Create & update milestones
    m1 = (
        await client.post(
            f"/api/v1/implementations/{project['id']}/milestones",
            headers=auth_headers_for(admin_user),
            json={"title": "Implement PII Detector", "sequence": 1},
        )
    ).json()["data"]
    m2 = (
        await client.post(
            f"/api/v1/implementations/{project['id']}/milestones",
            headers=auth_headers_for(admin_user),
            json={"title": "Integrate CI Staging Refresh", "sequence": 2},
        )
    ).json()["data"]

    await client.put(
        f"/api/v1/milestones/{m1['id']}",
        headers=auth_headers_for(admin_user),
        json={"status": "COMPLETED"},
    )

    proj_get = await client.get(
        f"/api/v1/implementations/{project['id']}",
        headers=auth_headers_for(regular_user),
    )
    assert proj_get.status_code == 200
    assert proj_get.json()["data"]["progress_percentage"] == 50.0

    # 4. Business Impact Metrics (planned vs actual separated)
    metric_resp = await client.post(
        f"/api/v1/implementations/{project['id']}/impact",
        headers=auth_headers_for(admin_user),
        json={
            "metric_name": "Engineering hours saved per week",
            "unit": "hours/week",
            "baseline_value": 0.0,
            "planned_value": 12.0,
            "measurement_period": "Q1 2027",
        },
    )
    assert metric_resp.status_code == 201
    metric = metric_resp.json()["data"]
    assert metric["actual_value"] is None

    # Update realised actual value
    metric_upd = await client.put(
        f"/api/v1/impact/{metric['id']}",
        headers=auth_headers_for(admin_user),
        json={"actual_value": 10.5},
    )
    assert metric_upd.status_code == 200
    assert metric_upd.json()["data"]["actual_value"] == 10.5

    # 5. Dashboard endpoints (SUPERADMIN sees organization-wide totals; regular_user sees personal scope)
    overview = await client.get(
        "/api/v1/dashboard/overview",
        headers=auth_headers_for(superadmin_user),
    )
    assert overview.status_code == 200
    ov_data = overview.json()["data"]
    assert ov_data["scope"] == "organization"
    assert ov_data["total_ideas"] == 2
    assert ov_data["in_implementation_ideas"] == 1
    assert ov_data["rejected_ideas"] == 1
    assert ov_data["approval_rate_percentage"] == 50.0
    assert ov_data["realised_impact_metrics_count"] == 1

    user_overview = await client.get(
        "/api/v1/dashboard/overview",
        headers=auth_headers_for(regular_user),
    )
    assert user_overview.status_code == 200
    assert user_overview.json()["data"]["scope"] == "personal"

    dept_stats = await client.get(
        "/api/v1/dashboard/department-stats",
        headers=auth_headers_for(superadmin_user),
    )
    assert dept_stats.status_code == 200
    assert len(dept_stats.json()["data"]) == 2

    impact_dash = await client.get(
        "/api/v1/dashboard/impact",
        headers=auth_headers_for(superadmin_user),
    )
    assert impact_dash.status_code == 200
    assert impact_dash.json()["data"]["by_unit"][0]["total_planned"] == 12.0
    assert impact_dash.json()["data"]["by_unit"][0]["total_realised"] == 10.5

    # Notifications generated for submitter
    notifs = await client.get(
        "/api/v1/notifications",
        headers=auth_headers_for(regular_user),
    )
    assert notifs.status_code == 200
    assert len(notifs.json()["data"]) >= 1
