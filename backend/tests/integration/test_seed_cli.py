import os

import pytest
from sqlalchemy import func, select

from app.infrastructure.database.models.ai_harness import AIAgent, AITool
from app.infrastructure.database.models.iot import Device, Telemetry
from app.infrastructure.database.seeds.ai_catalog import seed_catalog
from app.infrastructure.database.seeds.demo_data import seed_demo
from app.infrastructure.database.session import async_session_factory

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_INTEGRATION_TESTS") != "1",
    reason="Set RUN_DB_INTEGRATION_TESTS=1 with running PostgreSQL to execute seed CLI tests",
)


@pytest.mark.asyncio
async def test_seed_catalog_and_demo_are_idempotent():
    async with async_session_factory() as session:
        await seed_catalog(session)
        await seed_catalog(session)  # second run must succeed without duplicates

        await seed_demo(session)
        await seed_demo(session)  # second run must succeed without duplicates

        agent_count = (await session.execute(select(func.count()).select_from(AIAgent))).scalar_one()
        tool_count = (await session.execute(select(func.count()).select_from(AITool))).scalar_one()
        dev_count = (await session.execute(select(func.count()).select_from(Device))).scalar_one()
        tel_count = (
            await session.execute(select(func.count()).select_from(Telemetry))
        ).scalar_one()

        assert agent_count == 6
        assert tool_count == 45
        assert dev_count >= 6
        assert tel_count >= 1000
