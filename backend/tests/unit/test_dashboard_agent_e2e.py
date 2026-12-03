from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from app.ai_harness.policies.approval_engine import ApprovalEngine
from app.ai_harness.providers.base import LLMResponse, LLMToolCall
from app.ai_harness.providers.gateway import ModelGateway
from app.ai_harness.providers.mock_provider import MockLLMProvider
from app.ai_harness.registry.agent_registry import AgentRegistry
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.runtime.executor import AgentRuntime
from app.ai_harness.tools.dashboard_tools import (
    execute_approved_save_dashboard,
    register_dashboard_tools,
)
from app.ai_harness.tools.tool_executor import ToolExecutor
from app.core.rbac import Permission, WorkspaceRole, get_effective_permissions
from app.main import app
from app.modules.dashboards.validator import validate_dashboard_config


class _FakeDashboardSvc:
    def __init__(self) -> None:
        self.saved_dashboards: list[dict] = []

    async def list_dashboards(self, workspace_id: UUID, **kwargs):
        return list(self.saved_dashboards)

    async def get_dashboard(self, workspace_id: UUID, dashboard_id: UUID):
        return {"id": str(dashboard_id), "name": "Demo", "version": 1}

    async def validate_config(self, workspace_id: UUID, raw_config: dict):
        return validate_dashboard_config(raw_config, allowed_devices={"DEV-001": {"temperature"}})

    async def create_preview(self, workspace_id: UUID, user_id: UUID, raw_config: dict, execution_id=None):
        return {
            "preview_id": str(uuid4()),
            "workspace_id": str(workspace_id),
            "status": "READY",
            "dashboard_config": raw_config,
            "expires_at": (datetime.now(UTC) + timedelta(hours=24)).isoformat(),
        }

    async def create_dashboard(self, workspace_id: UUID, user_id: UUID, payload):
        rec = {"id": str(uuid4()), "version": 1, "name": payload.dashboard_config.name}
        self.saved_dashboards.append(rec)
        return rec

    async def update_dashboard(self, workspace_id: UUID, user_id: UUID, dashboard_id: UUID, payload):
        return {"id": str(dashboard_id), "version": payload.expected_version + 1}


class _FakeDevicePort:
    async def list_devices(self, workspace_id: UUID, **kwargs):
        return [
            {
                "id": str(uuid4()),
                "device_code": "DEV-001",
                "name": "Temp Sensor 01",
                "available_metrics": [{"name": "temperature", "unit": "°C"}],
            }
        ], 1


class _FakeDSPort:
    async def list_data_sources(self, workspace_id: UUID, **kwargs):
        return [{"source_code": "DS-001", "name": "MQTT", "source_type": "mqtt", "status": "ACTIVE"}]


@pytest.mark.asyncio
async def test_agt001_dashboard_builder_preview_approve_save_e2e():
    ws_id = uuid4()
    uid = uuid4()
    dash_svc = _FakeDashboardSvc()
    tool_reg = ToolRegistry()
    register_dashboard_tools(tool_reg, dash_svc, _FakeDevicePort(), _FakeDSPort())
    assert len(tool_reg.list_for_agent("AGT-001")) == 8

    proposed_cfg = {
        "schema_version": "1.0",
        "name": "Temperature Monitoring",
        "layout": {"columns": 12, "row_height": 80, "gap": 16},
        "widgets": [
            {
                "widget_key": "W-001",
                "type": "line_chart",
                "title": "Temperature Trend",
                "position": {"x": 0, "y": 0, "w": 12, "h": 4},
                "data_binding": {
                    "source_kind": "telemetry",
                    "device_ids": ["DEV-001"],
                    "metrics": ["temperature"],
                    "aggregation": "avg",
                    "interval": "1h",
                },
            }
        ],
    }

    mock_llm = MockLLMProvider(
        scripted_responses=[
            LLMResponse(
                content="",
                tool_calls=[LLMToolCall(id="db-1", name="list_dashboard_devices", arguments={})],
                provider="mock",
                model="mock-v1",
            ),
            LLMResponse(
                content="",
                tool_calls=[
                    LLMToolCall(
                        id="db-2",
                        name="validate_dashboard",
                        arguments={"dashboard_config": proposed_cfg},
                    )
                ],
                provider="mock",
                model="mock-v1",
            ),
            LLMResponse(
                content="",
                tool_calls=[
                    LLMToolCall(
                        id="db-3",
                        name="preview_dashboard",
                        arguments={"dashboard_config": proposed_cfg},
                    )
                ],
                provider="mock",
                model="mock-v1",
            ),
            LLMResponse(
                content="",
                tool_calls=[
                    LLMToolCall(
                        id="db-4",
                        name="save_dashboard",
                        arguments={
                            "dashboard_config": proposed_cfg,
                            "idempotency_key": "idem-save-001",
                        },
                    )
                ],
                provider="mock",
                model="mock-v1",
            ),
        ]
    )

    editor_perms = get_effective_permissions(WorkspaceRole.EDITOR)
    runtime = AgentRuntime(
        model_gateway=ModelGateway(mock_llm),
        agent_registry=AgentRegistry(),
        tool_registry=tool_reg,
        tool_executor=ToolExecutor(tool_reg),
    )

    rec = await runtime.execute(
        workspace_id=ws_id,
        user_id=uid,
        user_permissions=editor_perms,
        message="Create a temperature monitoring dashboard",
    )

    assert rec.agent_id == "AGT-001"
    assert rec.status == "WAITING_APPROVAL"
    assert len(dash_svc.saved_dashboards) == 0  # NOT persisted before approval!

    # Now approve via ApprovalEngine and execute approved save
    ap_engine = ApprovalEngine()
    pending_args = rec.response.data["pending_arguments"]  # type: ignore[union-attr]
    ap_rec = ap_engine.request_approval(
        execution_id=rec.execution_id,
        workspace_id=ws_id,
        tool_id="T-DB-008",
        tool_name="save_dashboard",
        requested_by=uid,
        action_summary="Save Temperature Monitoring dashboard",
        risk_level="MEDIUM",
        action_arguments=pending_args,
        required_permissions=[Permission.DASHBOARD_WRITE.value],
    )
    approved = ap_engine.approve(ws_id, ap_rec.approval_id, uid, editor_perms)
    save_result = await execute_approved_save_dashboard(approved, dash_svc)

    assert save_result["status"] == "SAVED"
    assert save_result["version"] == 1
    assert len(dash_svc.saved_dashboards) == 1


def test_phase4_dashboard_and_approval_routes_registered():
    paths = set(app.openapi()["paths"].keys())
    expected = {
        "/api/v1/dashboards",
        "/api/v1/dashboards/validate",
        "/api/v1/dashboards/previews/{preview_id}",
        "/api/v1/dashboards/{dashboard_id}",
        "/api/v1/widgets/types",
        "/api/v1/ai/approvals",
        "/api/v1/ai/approvals/{approval_id}",
        "/api/v1/ai/approvals/{approval_id}/approve",
        "/api/v1/ai/approvals/{approval_id}/reject",
    }
    assert expected.issubset(paths)
