from pathlib import Path
from uuid import UUID, uuid4

from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.tools.reporting_tools import register_reporting_tools
from app.modules.reporting.exporter import ManagedExportStore, render_report_export


class _DummyReportingSvc:
    async def get_monitoring_summary(self, workspace_id: UUID):
        return {"total_devices": 6, "online": 5, "offline": 1, "degraded": 0, "stale": 0}

    async def get_analytics_result(self, workspace_id: UUID, analysis_id: UUID):
        return {}

    async def get_anomaly_summary(self, workspace_id: UUID, start, end):
        return {"total": 0, "by_severity": {}}

    async def generate_report_draft(self, workspace_id: UUID, user_id: UUID, payload):
        return {"id": str(uuid4()), "status": "DRAFT", "sections": []}

    async def export_report(self, workspace_id: UUID, user_id: UUID, report_id: UUID, payload):
        return {"export_id": str(uuid4()), "status": "READY", "file_reference": "exp:123"}

    async def get_report(self, workspace_id: UUID, report_id: UUID):
        return {"id": str(report_id), "status": "DRAFT", "sections": []}


def test_render_report_export_and_managed_store(tmp_path: Path):
    sections = [{"title": "Overview", "content": "5 online, 1 offline"}]

    csv_bytes, csv_mime = render_report_export("Daily Report", sections, "csv")
    assert csv_mime == "text/csv"
    assert b"Daily Report" in csv_bytes

    pdf_bytes, pdf_mime = render_report_export("Daily Report", sections, "pdf")
    assert pdf_mime == "application/pdf"
    assert pdf_bytes.startswith(b"%PDF-1.4")

    xlsx_bytes, _ = render_report_export("Daily Report", sections, "xlsx")
    assert xlsx_bytes.startswith(b"PK")  # valid zip container

    store = ManagedExportStore(base_dir=tmp_path)
    ws_id = uuid4()
    exp_id = uuid4()
    ref = store.save_export(ws_id, exp_id, "csv", csv_bytes)
    assert ref == f"exp:{exp_id}"
    assert store.read_export(ws_id, exp_id, "csv") == csv_bytes


def test_register_reporting_tools_registers_all_7_agt005_tools():
    reg = ToolRegistry()
    register_reporting_tools(reg, _DummyReportingSvc())
    tools = reg.list_for_agent("AGT-005")
    assert len(tools) == 7
    assert {t.tool_id for t in tools} == {f"T-IR-00{i}" for i in range(1, 8)}
