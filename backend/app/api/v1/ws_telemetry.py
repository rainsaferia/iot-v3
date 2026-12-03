from uuid import UUID

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.ws_tickets import ws_ticket_store
from app.modules.telemetry.ws_hub import telemetry_ws_hub

router = APIRouter(tags=["ws-telemetry"])


@router.websocket("/ws/telemetry")
async def websocket_telemetry(
    websocket: WebSocket,
    token: str = Query(...),
    workspace_id: UUID = Query(...),
) -> None:
    ticket = ws_ticket_store.consume(token, expected_workspace_id=workspace_id)
    if ticket is None:
        await websocket.close(code=4401)
        return

    await telemetry_ws_hub.connect(workspace_id, websocket)
    try:
        while True:
            msg = await websocket.receive_json()
            if isinstance(msg, dict) and msg.get("action") == "subscribe":
                raw_ids = msg.get("device_ids")
                device_ids = [str(d) for d in raw_ids] if isinstance(raw_ids, list) else None
                telemetry_ws_hub.update_subscription(workspace_id, websocket, device_ids)
                await websocket.send_json(
                    {"event": "subscribed", "device_ids": device_ids or []}
                )
    except WebSocketDisconnect:
        telemetry_ws_hub.disconnect(workspace_id, websocket)
    except Exception:
        telemetry_ws_hub.disconnect(workspace_id, websocket)
