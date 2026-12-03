import math
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.infrastructure.database.models.analytics import DetectionRule
from app.infrastructure.database.models.dashboard import Dashboard, DashboardWidget
from app.infrastructure.database.models.identity import User, Workspace, WorkspaceMember
from app.infrastructure.database.models.iot import (
    DataSource,
    Device,
    DeviceGroup,
    Gateway,
    Telemetry,
)

DEMO_PASSWORD = "ZorivaDemoPass!2026"


async def _get_or_create_user(session: AsyncSession, email: str, full_name: str) -> User:
    res = await session.execute(select(User).where(User.email == email))
    user = res.scalar_one_or_none()
    if user is None:
        user = User(email=email, password_hash=hash_password(DEMO_PASSWORD), full_name=full_name)
        session.add(user)
        await session.flush()
    return user


async def _get_or_create_workspace(
    session: AsyncSession, slug: str, name: str, creator_id
) -> Workspace:
    res = await session.execute(select(Workspace).where(Workspace.slug == slug))
    ws = res.scalar_one_or_none()
    if ws is None:
        ws = Workspace(slug=slug, name=name, created_by=creator_id)
        session.add(ws)
        await session.flush()
    return ws


async def seed_demo(session: AsyncSession) -> dict[str, int]:
    """Idempotently seed demo workspaces, 4 RBAC users, 6 devices, 7d telemetry, rules & dashboard."""
    owner_a = await _get_or_create_user(session, "owner@zoriva.local", "Plant A Owner")
    admin_a = await _get_or_create_user(session, "admin@zoriva.local", "Plant A Admin")
    editor_a = await _get_or_create_user(session, "editor@zoriva.local", "Plant A Editor")
    viewer_a = await _get_or_create_user(session, "viewer@zoriva.local", "Plant A Viewer")
    owner_b = await _get_or_create_user(session, "owner-b@zoriva.local", "Plant B Owner")

    ws_a = await _get_or_create_workspace(session, "demo-plant-a", "Demo Plant A", owner_a.id)
    ws_b = await _get_or_create_workspace(session, "demo-plant-b", "Demo Plant B", owner_b.id)

    memberships = [
        (ws_a.id, owner_a.id, "OWNER"),
        (ws_a.id, admin_a.id, "ADMIN"),
        (ws_a.id, editor_a.id, "EDITOR"),
        (ws_a.id, viewer_a.id, "VIEWER"),
        (ws_b.id, owner_b.id, "OWNER"),
    ]
    for ws_id, user_id, role in memberships:
        await session.execute(
            insert(WorkspaceMember)
            .values(workspace_id=ws_id, user_id=user_id, role=role)
            .on_conflict_do_nothing(constraint="uq_workspace_members_ws_user")
        )

    now = datetime.now(UTC).replace(second=0, microsecond=0)

    # Gateway
    await session.execute(
        insert(Gateway)
        .values(
            workspace_id=ws_a.id,
            gateway_code="GW-001",
            name="Primary Plant A Gateway",
            status="ONLINE",
            last_seen_at=now,
        )
        .on_conflict_do_nothing(constraint="uq_gateways_ws_code")
    )
    gw = (
        await session.execute(
            select(Gateway).where(Gateway.workspace_id == ws_a.id, Gateway.gateway_code == "GW-001")
        )
    ).scalar_one()

    # Device Groups
    groups: dict[str, DeviceGroup] = {}
    for gname, gdesc in [
        ("production", "Production floor industrial sensors"),
        ("utilities", "Power and water utility meters"),
    ]:
        await session.execute(
            insert(DeviceGroup)
            .values(workspace_id=ws_a.id, name=gname, description=gdesc)
            .on_conflict_do_nothing(constraint="uq_device_groups_ws_name")
        )
        groups[gname] = (
            await session.execute(
                select(DeviceGroup).where(
                    DeviceGroup.workspace_id == ws_a.id, DeviceGroup.name == gname
                )
            )
        ).scalar_one()

    # Data Source
    await session.execute(
        insert(DataSource)
        .values(
            workspace_id=ws_a.id,
            source_code="DS-SIM-001",
            name="Demo Plant A Simulator",
            source_type="simulator",
            status="ACTIVE",
            config={"topic_prefix": "zoriva/demo-plant-a/devices"},
        )
        .on_conflict_do_nothing(constraint="uq_data_sources_ws_code")
    )
    ds = (
        await session.execute(
            select(DataSource).where(
                DataSource.workspace_id == ws_a.id, DataSource.source_code == "DS-SIM-001"
            )
        )
    ).scalar_one()

    # 6 Devices (DEV-006 intentionally OFFLINE for AGT-003 testing)
    device_specs = [
        ("DEV-001", "Temperature Sensor 01", "temperature_sensor", "Production Line A", "production", "ONLINE", None, [{"name": "temperature", "unit": "°C", "type": "numeric"}], 28.0, 4.5, "temperature", "°C"),
        ("DEV-002", "Humidity Sensor 01", "humidity_sensor", "Production Line A", "production", "ONLINE", None, [{"name": "humidity", "unit": "%", "type": "numeric"}], 65.0, 8.0, "humidity", "%"),
        ("DEV-003", "Pressure Sensor 01", "pressure_sensor", "Boiler Room", "production", "ONLINE", None, [{"name": "pressure", "unit": "kPa", "type": "numeric"}], 101.5, 3.0, "pressure", "kPa"),
        ("DEV-004", "Energy Meter 01", "energy_meter", "Main Panel", "utilities", "ONLINE", None, [{"name": "energy_kwh", "unit": "kWh", "type": "numeric"}], 140.0, 25.0, "energy_kwh", "kWh"),
        ("DEV-005", "Water Flow Meter 01", "flow_sensor", "Cooling Tower", "utilities", "ONLINE", None, [{"name": "flow_rate", "unit": "L/min", "type": "numeric"}], 45.0, 6.0, "flow_rate", "L/min"),
        ("DEV-006", "Backup Temp Sensor 02", "temperature_sensor", "Warehouse B", "production", "OFFLINE", "HEARTBEAT_TIMEOUT", [{"name": "temperature", "unit": "°C", "type": "numeric"}], 26.0, 2.0, None, None),
    ]

    devices: dict[str, Device] = {}
    for code, name, dtype, loc, grp, status, reason, metrics, *_ in device_specs:
        last_seen = now if status == "ONLINE" else now - timedelta(hours=2)
        await session.execute(
            insert(Device)
            .values(
                workspace_id=ws_a.id,
                device_code=code,
                name=name,
                device_type=dtype,
                location=loc,
                gateway_id=gw.id,
                device_group_id=groups[grp].id,
                data_source_id=ds.id,
                status=status,
                status_reason=reason,
                last_seen_at=last_seen,
                last_heartbeat_at=last_seen,
                available_metrics=metrics,
            )
            .on_conflict_do_nothing(constraint="uq_devices_ws_code")
        )
        devices[code] = (
            await session.execute(
                select(Device).where(Device.workspace_id == ws_a.id, Device.device_code == code)
            )
        ).scalar_one()

    # 7 days telemetry at 30-min steps (336 points x 5 devices = 1,680 deterministic rows)
    telemetry_rows: list[dict] = []
    steps = 7 * 48
    start_time = now - timedelta(days=7)
    for code, _, _, _, _, _, _, _, base, amp, metric_name, unit in device_specs:
        if not metric_name:
            continue
        dev = devices[code]
        for i in range(steps):
            ts = start_time + timedelta(minutes=30 * i)
            val = round(base + amp * math.sin(2 * math.pi * (i % 48) / 48.0), 2)
            telemetry_rows.append(
                {
                    "workspace_id": ws_a.id,
                    "device_id": dev.id,
                    "metric_name": metric_name,
                    "value_numeric": val,
                    "unit": unit,
                    "quality": "valid",
                    "source": "simulator",
                    "recorded_at": ts,
                }
            )

    for chunk_start in range(0, len(telemetry_rows), 500):
        chunk = telemetry_rows[chunk_start : chunk_start + 500]
        await session.execute(
            insert(Telemetry)
            .values(chunk)
            .on_conflict_do_nothing(
                index_elements=["workspace_id", "device_id", "metric_name", "recorded_at"]
            )
        )

    # 2 Detection Rules (idempotent check by device + metric + method)
    for code, metric, upper, unit in [
        ("DEV-001", "temperature", 70.0, "°C"),
        ("DEV-003", "pressure", 115.0, "kPa"),
    ]:
        dev = devices[code]
        existing_rule = (
            await session.execute(
                select(DetectionRule).where(
                    DetectionRule.workspace_id == ws_a.id,
                    DetectionRule.device_id == dev.id,
                    DetectionRule.metric_name == metric,
                    DetectionRule.method == "threshold",
                )
            )
        ).scalar_one_or_none()
        if existing_rule is None:
            session.add(
                DetectionRule(
                    workspace_id=ws_a.id,
                    device_id=dev.id,
                    metric_name=metric,
                    method="threshold",
                    params={"lower_bound": 0.0, "upper_bound": upper, "unit": unit},
                    created_by=admin_a.id,
                )
            )

    # 1 Sample Dashboard (12-column schema v1.0)
    existing_dash = (
        await session.execute(
            select(Dashboard).where(
                Dashboard.workspace_id == ws_a.id,
                Dashboard.name == "Plant A Operations Overview",
                Dashboard.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if existing_dash is None:
        dash = Dashboard(
            workspace_id=ws_a.id,
            name="Plant A Operations Overview",
            description="Default demo monitoring dashboard (12-column grid).",
            layout={"columns": 12, "row_height": 80, "gap": 16},
            schema_version="1.0",
            is_published=True,
            created_by=owner_a.id,
        )
        session.add(dash)
        await session.flush()
        session.add_all(
            [
                DashboardWidget(
                    dashboard_id=dash.id,
                    workspace_id=ws_a.id,
                    widget_key="W-001",
                    widget_type="line_chart",
                    title="Temperature Trend (DEV-001)",
                    position={"x": 0, "y": 0, "w": 6, "h": 4},
                    data_binding={
                        "source_kind": "telemetry",
                        "device_ids": ["DEV-001"],
                        "metrics": ["temperature"],
                        "aggregation": "avg",
                        "interval": "1h",
                    },
                    visual_config={"smooth": True, "show_legend": True},
                ),
                DashboardWidget(
                    dashboard_id=dash.id,
                    workspace_id=ws_a.id,
                    widget_key="W-002",
                    widget_type="line_chart",
                    title="Humidity Trend (DEV-002)",
                    position={"x": 6, "y": 0, "w": 6, "h": 4},
                    data_binding={
                        "source_kind": "telemetry",
                        "device_ids": ["DEV-002"],
                        "metrics": ["humidity"],
                        "aggregation": "avg",
                        "interval": "1h",
                    },
                    visual_config={"smooth": True, "show_legend": True},
                ),
            ]
        )

    await session.commit()
    return {
        "workspaces": 2,
        "users": 5,
        "devices": len(device_specs),
        "telemetry_rows_prepared": len(telemetry_rows),
    }
