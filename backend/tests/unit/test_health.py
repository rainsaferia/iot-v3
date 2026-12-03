import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_health_endpoint_returns_ok_and_request_id():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/health")

    assert res.status_code == 200
    assert "X-Request-Id" in res.headers
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "zoriva-iot-ai-harness"


@pytest.mark.asyncio
async def test_not_found_uses_standard_error_envelope():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/api/v1/does-not-exist")

    assert res.status_code == 404
    body = res.json()
    assert "error" in body
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["retryable"] is False
    assert "request_id" in body["error"]
