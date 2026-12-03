from app.infrastructure.database.base import Base
from app.infrastructure.database import models  # noqa: F401

EXPECTED_TABLES = {
    "users",
    "user_sessions",
    "workspaces",
    "workspace_members",
    "gateways",
    "device_groups",
    "data_sources",
    "devices",
    "telemetry",
    "device_events",
    "dashboards",
    "dashboard_widgets",
    "dashboard_previews",
    "detection_rules",
    "anomalies",
    "analytics_results",
    "reports",
    "report_exports",
    "workflows",
    "workflow_executions",
    "alerts",
    "notification_recipients",
    "notifications",
    "ai_agents",
    "ai_tools",
    "ai_agent_tools",
    "prompt_versions",
    "prompt_evaluations",
    "conversations",
    "conversation_messages",
    "agent_executions",
    "ai_tool_executions",
    "ai_action_approvals",
    "agent_memories",
    "idempotency_records",
    "audit_logs",
}


def test_all_36_canonical_tables_are_registered_in_metadata():
    registered = set(Base.metadata.tables.keys())
    missing = EXPECTED_TABLES - registered
    assert not missing, f"Missing ORM tables: {missing}"
    assert len(registered) == len(EXPECTED_TABLES)
