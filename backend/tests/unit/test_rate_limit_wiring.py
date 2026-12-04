from collections.abc import AsyncGenerator
from typing import Any

from fastapi.testclient import TestClient

from app.core.rate_limit import AUTH_LOGIN_LIMIT, rate_limiter
from app.infrastructure.database.session import get_db_session
from app.main import app


class _EmptyResult:
    def scalar_one_or_none(self) -> Any:
        return None


class _DummySession:
    async def execute(self, stmt: Any) -> _EmptyResult:
        return _EmptyResult()


async def _override_db() -> AsyncGenerator[_DummySession, None]:
    yield _DummySession()


def test_auth_login_endpoint_enforces_429_rate_limit() -> None:
    rate_limiter.reset()
    app.dependency_overrides[get_db_session] = _override_db
    try:
        client = TestClient(app)
        limit, _window = AUTH_LOGIN_LIMIT
        for _ in range(limit):
            res = client.post(
                "/api/v1/auth/login",
                json={"email": "nobody@zoriva.io", "password": "wrong-password-123"},
            )
            assert res.status_code == 401

        blocked = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@zoriva.io", "password": "wrong-password-123"},
        )
        assert blocked.status_code == 429
        body = blocked.json()
        assert body["error"]["code"] == "RATE_LIMITED"
    finally:
        app.dependency_overrides.pop(get_db_session, None)
        rate_limiter.reset()
