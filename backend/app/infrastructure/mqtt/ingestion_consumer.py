import asyncio
import json
from datetime import UTC, datetime
from typing import Any

import aiomqtt
import structlog
from sqlalchemy import select, update

from app.core.config import settings
from app.infrastructure.database.models.identity import Workspace
from app.infrastructure.database.models.iot import Device
from app.infrastructure.database.session import async_session_factory
from app.modules.telemetry.normalizer import parse_mqtt_topic
from app.modules.telemetry.schemas import TelemetryIngestRequest
from app.modules.telemetry.service import TelemetryService

logger = structlog.get_logger(__name__)


class MQTTIngestionConsumer:
    """Consumes canonical MQTT telemetry and heartbeat topics into TelemetryService."""

    def __init__(self, ws_hub: Any = None) -> None:
        self.ws_hub = ws_hub

    async def handle_message(self, topic: str, payload_bytes: bytes) -> None:
        parsed_topic = parse_mqtt_topic(topic)
        payload = json.loads(payload_bytes.decode("utf-8"))

        async with async_session_factory() as session:
            ws_res = await session.execute(
                select(Workspace).where(Workspace.slug == parsed_topic.workspace_slug)
            )
            workspace = ws_res.scalar_one_or_none()
            if workspace is None:
                logger.warning("mqtt_unknown_workspace", slug=parsed_topic.workspace_slug)
                return

            if parsed_topic.channel == "heartbeat":
                await session.execute(
                    update(Device)
                    .where(
                        Device.workspace_id == workspace.id,
                        Device.device_code == parsed_topic.device_code,
                        Device.deleted_at.is_(None),
                    )
                    .values(last_heartbeat_at=datetime.now(UTC))
                )
                await session.commit()
                return

            service = TelemetryService(session, ws_hub=self.ws_hub)
            req = TelemetryIngestRequest.model_validate(
                {
                    "source": "mqtt",
                    "items": [
                        {
                            "device_code": parsed_topic.device_code,
                            "timestamp": payload.get("timestamp"),
                            "metrics": payload.get("metrics", {}),
                            "units": payload.get("units", {}),
                            "metadata": payload.get("metadata", {}),
                        }
                    ],
                }
            )
            await service.ingest_batch(workspace.id, req)

    async def run_forever(self, reconnect_seconds: int = 5) -> None:
        while True:
            try:
                async with aiomqtt.Client(
                    hostname=settings.mqtt_host, port=settings.mqtt_port
                ) as client:
                    await client.subscribe("zoriva/+/devices/+/telemetry")
                    await client.subscribe("zoriva/+/devices/+/heartbeat")
                    async for message in client.messages:
                        try:
                            await self.handle_message(str(message.topic), bytes(message.payload))
                        except Exception as exc:
                            logger.warning(
                                "mqtt_message_processing_failed",
                                topic=str(message.topic),
                                error=str(exc),
                            )
            except aiomqtt.MqttError as exc:
                logger.warning("mqtt_connection_lost", error=str(exc))
                await asyncio.sleep(reconnect_seconds)
