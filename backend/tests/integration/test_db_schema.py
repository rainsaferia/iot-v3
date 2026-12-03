import os
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.infrastructure.database.session import async_session_factory
from tests.unit.test_models_metadata import EXPECTED_TABLES

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_INTEGRATION_TESTS") != "1",
    reason="Set RUN_DB_INTEGRATION_TESTS=1 with running PostgreSQL to execute DB integration tests",
)


@pytest.mark.asyncio
async def test_all_tables_exist_and_telemetry_dedup_works():
    async with async_session_factory() as session:
        rows = await session.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
        )
        existing = {r[0] for r in rows.fetchall()}
        missing = EXPECTED_TABLES - existing
        assert not missing, f"Missing PostgreSQL tables: {missing}"

        ws_id = uuid4()
        dev_id = uuid4()
        ts = datetime(2026, 12, 3, 10, 0, 0, tzinfo=timezone.utc)

        await session.execute(
            text(
                """
                INSERT INTO telemetry (workspace_id, device_id, metric_name, value_numeric, unit, recorded_at)
                VALUES (:ws, :dev, 'temperature', 28.5, '°C', :ts)
                """
            ),
            {"ws": ws_id, "dev": dev_id, "ts": ts},
        )
        await session.commit()

        with pytest.raises(IntegrityError):
            await session.execute(
                text(
                    """
                    INSERT INTO telemetry (workspace_id, device_id, metric_name, value_numeric, unit, recorded_at)
                    VALUES (:ws, :dev, 'temperature', 29.0, '°C', :ts)
                    """
                ),
                {"ws": ws_id, "dev": dev_id, "ts": ts},
            )
            await session.commit()
        await session.rollback()
