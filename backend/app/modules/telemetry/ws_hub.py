from dataclasses import dataclass, field
from typing import Any
from uuid import UUID


@dataclass
class _WSClientSubscription:
    websocket: Any
    device_ids: set[str] | None = field(default=None)


class TelemetryWSHub:
    """Workspace-isolated WebSocket hub for live telemetry & device status updates."""

    def __init__(self) -> None:
        self._connections: dict[UUID, list[_WSClientSubscription]] = {}

    async def connect(self, workspace_id: UUID, websocket: Any) -> None:
        await websocket.accept()
        self._connections.setdefault(workspace_id, []).append(
            _WSClientSubscription(websocket=websocket)
        )

    def disconnect(self, workspace_id: UUID, websocket: Any) -> None:
        clients = self._connections.get(workspace_id, [])
        self._connections[workspace_id] = [c for c in clients if c.websocket is not websocket]
        if not self._connections[workspace_id]:
            self._connections.pop(workspace_id, None)

    def update_subscription(
        self, workspace_id: UUID, websocket: Any, device_ids: list[str] | None
    ) -> None:
        for client in self._connections.get(workspace_id, []):
            if client.websocket is websocket:
                client.device_ids = set(device_ids) if device_ids else None
                break

    async def broadcast(self, workspace_id: UUID, device_code: str, payload: dict[str, Any]) -> int:
        clients = list(self._connections.get(workspace_id, []))
        sent = 0
        dead: list[Any] = []
        for client in clients:
            if client.device_ids is not None and device_code not in client.device_ids:
                continue
            try:
                await client.websocket.send_json(payload)
                sent += 1
            except Exception:
                dead.append(client.websocket)
        for ws in dead:
            self.disconnect(workspace_id, ws)
        return sent


telemetry_ws_hub = TelemetryWSHub()
