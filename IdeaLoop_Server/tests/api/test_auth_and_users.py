"""API tests for authentication, RBAC, role escalation prevention, and user management."""

import pytest

from app.utils.enums import Role
from tests.conftest import auth_headers_for


@pytest.mark.asyncio
async def test_health_and_docs_endpoints(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    openapi = await client.get("/openapi.json")
    assert openapi.status_code == 200
    assert "paths" in openapi.json()

    docs = await client.get("/docs")
    assert docs.status_code == 200


@pytest.mark.asyncio
async def test_auth_me_and_rbac_restrictions(client, regular_user, admin_user, superadmin_user):
    # Unauthenticated request rejected
    unauth = await client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    # Regular user can access /auth/me and /users/me
    me = await client.get("/api/v1/auth/me", headers=auth_headers_for(regular_user))
    assert me.status_code == 200
    assert me.json()["data"]["role"] == Role.USER.value

    # Regular user cannot list all users or view audit logs
    list_forbidden = await client.get("/api/v1/users", headers=auth_headers_for(regular_user))
    assert list_forbidden.status_code == 403

    audit_forbidden = await client.get(
        "/api/v1/admin/audit-logs", headers=auth_headers_for(regular_user)
    )
    assert audit_forbidden.status_code == 403

    # Regular user cannot escalate role via PUT /users/me (extra fields ignored / role unchanged)
    profile_update = await client.put(
        "/api/v1/users/me",
        headers=auth_headers_for(regular_user),
        json={"full_name": "Updated Regular Name", "role": "SUPERADMIN"},
    )
    assert profile_update.status_code == 200
    assert profile_update.json()["data"]["full_name"] == "Updated Regular Name"
    assert profile_update.json()["data"]["role"] == Role.USER.value

    # Regular user and ADMIN cannot change roles
    user_role_attempt = await client.patch(
        f"/api/v1/users/{regular_user.id}/role",
        headers=auth_headers_for(regular_user),
        json={"role": "ADMIN"},
    )
    assert user_role_attempt.status_code == 403

    admin_role_attempt = await client.patch(
        f"/api/v1/users/{regular_user.id}/role",
        headers=auth_headers_for(admin_user),
        json={"role": "ADMIN"},
    )
    assert admin_role_attempt.status_code == 403

    # ADMIN can list users and view audit logs
    admin_list = await client.get("/api/v1/users", headers=auth_headers_for(admin_user))
    assert admin_list.status_code == 200
    assert admin_list.json()["meta"]["total"] >= 3

    # SUPERADMIN can promote USER to ADMIN and audit log is recorded
    promote = await client.patch(
        f"/api/v1/users/{regular_user.id}/role",
        headers=auth_headers_for(superadmin_user),
        json={"role": "ADMIN", "reason": "Appointed innovation reviewer"},
    )
    assert promote.status_code == 200
    assert promote.json()["data"]["role"] == Role.ADMIN.value

    audit_logs = await client.get(
        "/api/v1/admin/audit-logs?action=USER_ROLE_CHANGED",
        headers=auth_headers_for(admin_user),
    )
    assert audit_logs.status_code == 200
    assert len(audit_logs.json()["data"]) >= 1
