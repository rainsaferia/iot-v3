import os
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_INTEGRATION_TESTS") != "1",
    reason="Set RUN_DB_INTEGRATION_TESTS=1 with running PostgreSQL to execute auth integration tests",
)


@pytest.mark.asyncio
async def test_auth_lifecycle_refresh_reuse_and_cross_workspace_isolation():
    transport = ASGITransport(app=app)
    suffix = uuid4().hex[:8]
    email_a = f"usera_{suffix}@zoriva.test"
    email_b = f"userb_{suffix}@zoriva.test"
    password = "ZorivaStrongPass!2026"

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Register User A & User B
        assert (
            await client.post(
                "/api/v1/auth/register",
                json={"email": email_a, "password": password, "full_name": "User A"},
            )
        ).status_code == 201
        assert (
            await client.post(
                "/api/v1/auth/register",
                json={"email": email_b, "password": password, "full_name": "User B"},
            )
        ).status_code == 201

        # Login User A & User B
        login_a = await client.post(
            "/api/v1/auth/login", json={"email": email_a, "password": password}
        )
        assert login_a.status_code == 200
        tokens_a = login_a.json()["data"]

        login_b = await client.post(
            "/api/v1/auth/login", json={"email": email_b, "password": password}
        )
        assert login_b.status_code == 200
        tokens_b = login_b.json()["data"]

        # Create Workspace A as User A
        ws_a_res = await client.post(
            "/api/v1/workspaces",
            headers={"Authorization": f"Bearer {tokens_a['access_token']}"},
            json={"name": "Plant A", "slug": f"plant-a-{suffix}"},
        )
        assert ws_a_res.status_code == 201
        ws_a_id = ws_a_res.json()["data"]["id"]

        # User B attempts to access Workspace A members -> 403 WORKSPACE_ACCESS_DENIED
        forbidden = await client.get(
            f"/api/v1/workspaces/{ws_a_id}/members",
            headers={
                "Authorization": f"Bearer {tokens_b['access_token']}",
                "X-Workspace-Id": ws_a_id,
            },
        )
        assert forbidden.status_code == 403
        assert forbidden.json()["error"]["code"] == "WORKSPACE_ACCESS_DENIED"

        # Refresh token rotation + reuse detection
        refreshed = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": tokens_a["refresh_token"]}
        )
        assert refreshed.status_code == 200

        reused = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": tokens_a["refresh_token"]}
        )
        assert reused.status_code == 401
        assert reused.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"
