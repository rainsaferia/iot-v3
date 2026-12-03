from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.core.ws_tickets import WSTicketStore
from app.modules.telemetry.ws_hub import TelemetryWSHub


class _FakeWebSocket:
    def __init__(self) -> None:
        self.accepted = False
        self.sent: list[dict] = []

    async def accept(self) -> None:
        self.accepted = True

    async def send_json(self, payload: dict) -> None:
        self.sent.append(payload)


def test_ws_ticket_is_single_use_ttl_and_workspace_scoped():
    store = WSTicketStore(ttl_seconds=30)
    uid = uuid4()
    ws_a = uuid4()
    ws_b = uuid4()
    now = datetime(2026, 12, 3, 12, 0, 0, tzinfo=UTC)

    ticket_a = store.issue(uid, ws_a, now=now)
    # Wrong workspace rejected
    assert store.consume(ticket_a, expected_workspace_id=ws_b, now=now) is None
    # Ticket was popped (single-use)
    assert store.consume(ticket_a, expected_workspace_id=ws_a, now=now) is None

    # Valid consumption
    ticket_ok = store.issue(uid, ws_a, now=now)
    consumed = store.consume(ticket_ok, expected_workspace_id=ws_a, now=now + timedelta(seconds=10))
    assert consumed is not None
    assert consumed.user_id == uid
    # Second use fails
    assert store.consume(ticket_ok, expected_workspace_id=ws_a, now=now + timedelta(seconds=11)) is None

    # Expired ticket fails
    ticket_exp = store.issue(uid, ws_a, now=now)
    assert store.consume(ticket_exp, expected_workspace_id=ws_a, now=now + timedelta(seconds=31)) is None


@pytest.mark.asyncio
async def test_telemetry_ws_hub_isolates_workspaces_and_device_subscriptions():
    hub = TelemetryWSHub()
    ws_a = uuid4()
    ws_b = uuid4()

    sock_a1 = _FakeWebSocket()
    sock_a2 = _FakeWebSocket()
    sock_b = _FakeWebSocket()

    await hub.connect(ws_a, sock_a1)
    await hub.connect(ws_a, sock_a2)
    await hub.connect(ws_b, sock_b)

    hub.update_subscription(ws_a, sock_a1, ["DEV-001"])
    hub.update_subscription(ws_a, sock_a2, ["DEV-002"])

    payload = {"event": "telemetry.update", "device_id": "DEV-001", "metrics": {"temperature": 28.5}}
    sent_count = await hub.broadcast(ws_a, "DEV-001", payload)

    assert sent_count == 1
    assert sock_a1.sent == [payload]
    assert sock_a2.sent == []
    assert sock_b.sent == []
