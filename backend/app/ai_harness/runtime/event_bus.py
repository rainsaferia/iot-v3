import asyncio
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.ai_harness.schemas.execution import ExecutionEvent

TERMINAL_SSE_EVENTS = frozenset({"execution.completed", "execution.failed", "approval.required"})


def format_sse_event(event_name: str, data: dict[str, Any]) -> str:
    payload = json.dumps(data, ensure_ascii=False, default=str)
    return f"event: {event_name}\ndata: {payload}\n\n"


class ExecutionEventBus:
    """In-process async event bus for SSE execution progress streaming (API-007 §4.1)."""

    def __init__(self) -> None:
        self._history: dict[UUID, list[ExecutionEvent]] = {}
        self._subscribers: dict[UUID, list[asyncio.Queue[ExecutionEvent]]] = {}

    async def publish(self, execution_id: UUID, event_name: str, data: dict[str, Any]) -> None:
        event = ExecutionEvent(event=event_name, data=data, timestamp=datetime.now(UTC))
        self._history.setdefault(execution_id, []).append(event)
        for queue in list(self._subscribers.get(execution_id, [])):
            await queue.put(event)

    def get_history(self, execution_id: UUID) -> list[ExecutionEvent]:
        return list(self._history.get(execution_id, []))

    async def subscribe(
        self, execution_id: UUID, heartbeat_seconds: float = 15.0
    ) -> AsyncIterator[str]:
        queue: asyncio.Queue[ExecutionEvent] = asyncio.Queue()
        self._subscribers.setdefault(execution_id, []).append(queue)
        try:
            for past_event in list(self._history.get(execution_id, [])):
                yield format_sse_event(past_event.event, past_event.data)
                if past_event.event in TERMINAL_SSE_EVENTS:
                    return

            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=heartbeat_seconds)
                    yield format_sse_event(event.event, event.data)
                    if event.event in TERMINAL_SSE_EVENTS:
                        return
                except TimeoutError:
                    yield format_sse_event("heartbeat", {"ts": datetime.now(UTC).isoformat()})
        finally:
            subs = self._subscribers.get(execution_id, [])
            if queue in subs:
                subs.remove(queue)
