from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from app.ai_harness.context.memory_manager import PostgresMemoryManager


class _FakeResult:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def scalar_one_or_none(self) -> Any:
        return self._items[0] if self._items else None

    def scalars(self) -> "_FakeResult":
        return self

    def all(self) -> list[Any]:
        return list(self._items)


class _FakeAsyncSession:
    def __init__(self) -> None:
        self.added: list[Any] = []
        self.executed: list[Any] = []
        self.commits: int = 0
        self.next_results: list[list[Any]] = []

    def add(self, obj: Any) -> None:
        self.added.append(obj)

    async def commit(self) -> None:
        self.commits += 1

    async def execute(self, stmt: Any) -> _FakeResult:
        self.executed.append(stmt)
        items = self.next_results.pop(0) if self.next_results else []
        return _FakeResult(items)


@pytest.mark.asyncio
async def test_postgres_memory_manager_loads_recent_messages_and_preferences() -> None:
    session = _FakeAsyncSession()
    mgr = PostgresMemoryManager(session)  # type: ignore[arg-type]
    ws_id = uuid4()
    user_id = uuid4()
    conv_id = uuid4()

    fake_conv = SimpleNamespace(
        summary="Earlier conversation summary",
        active_context={"device_code": "DEV-01"},
    )
    # Returned in DESC order from DB, PostgresMemoryManager reverses them to chronological
    fake_msgs = [
        SimpleNamespace(role="assistant", content="Latest reply"),
        SimpleNamespace(role="user", content="First question"),
    ]
    fake_prefs = [
        SimpleNamespace(memory_key="preferred_temperature_unit", memory_value={"value": "C"}),
    ]
    session.next_results = [[fake_conv], fake_msgs, fake_prefs]

    bundle = await mgr.load_context(
        workspace_id=ws_id,
        user_id=user_id,
        conversation_id=conv_id,
        query="temperature?",
    )
    assert bundle.conversation_summary == "Earlier conversation summary"
    assert bundle.task_context == {"device_code": "DEV-01"}
    assert [m["content"] for m in bundle.recent_messages] == ["First question", "Latest reply"]
    assert bundle.preferences["preferred_temperature_unit"] == {"value": "C"}


@pytest.mark.asyncio
async def test_postgres_memory_manager_append_and_preference_allowlist() -> None:
    session = _FakeAsyncSession()
    mgr = PostgresMemoryManager(session)  # type: ignore[arg-type]
    ws_id = uuid4()
    user_id = uuid4()
    conv_id = uuid4()

    msg = await mgr.append_message(ws_id, conv_id, "user", "Check boiler DEV-01")
    assert msg.role == "user"
    assert msg.content == "Check boiler DEV-01"
    assert session.commits == 1

    await mgr.upsert_preference(ws_id, user_id, "preferred_timezone", "Asia/Jakarta", "user_explicit")
    assert session.commits == 2

    with pytest.raises(ValueError, match="not allowlisted"):
        await mgr.upsert_preference(ws_id, user_id, "arbitrary_secret_key", "123", "user_explicit")
