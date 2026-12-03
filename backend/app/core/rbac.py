from collections.abc import Iterable
from enum import StrEnum


class WorkspaceRole(StrEnum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    EDITOR = "EDITOR"
    VIEWER = "VIEWER"


class Permission(StrEnum):
    AI_CHAT = "ai.chat"
    AI_EXECUTION_READ = "ai.execution.read"
    AI_AUDIT_READ = "ai.audit.read"
    DASHBOARD_READ = "dashboard.read"
    DASHBOARD_VALIDATE = "dashboard.validate"
    DASHBOARD_PREVIEW = "dashboard.preview"
    DASHBOARD_CREATE = "dashboard.create"
    DASHBOARD_WRITE = "dashboard.write"
    DASHBOARD_DELETE = "dashboard.delete"
    WIDGET_READ = "widget.read"
    DEVICE_READ = "device.read"
    DEVICE_WRITE = "device.write"
    DEVICE_DELETE = "device.delete"
    GATEWAY_READ = "gateway.read"
    DATASOURCE_READ = "datasource.read"
    DATASOURCE_WRITE = "datasource.write"
    TELEMETRY_READ = "telemetry.read"
    TELEMETRY_INGEST = "telemetry.ingest"
    ANALYTICS_READ = "analytics.read"
    ANALYTICS_EXECUTE = "analytics.execute"
    ANOMALY_READ = "anomaly.read"
    ANOMALY_EXECUTE = "anomaly.execute"
    ANOMALY_WRITE = "anomaly.write"
    MONITORING_READ = "monitoring.read"
    REPORT_READ = "report.read"
    REPORT_CREATE = "report.create"
    REPORT_EXPORT = "report.export"
    WORKFLOW_READ = "workflow.read"
    WORKFLOW_VALIDATE = "workflow.validate"
    WORKFLOW_CREATE = "workflow.create"
    WORKFLOW_UPDATE = "workflow.update"
    WORKFLOW_ACTIVATE = "workflow.activate"
    WORKFLOW_DEACTIVATE = "workflow.deactivate"
    NOTIFICATION_SEND = "notification.send"
    APPROVAL_READ = "approval.read"
    PROMPT_MANAGE = "prompt.manage"
    WORKSPACE_MANAGE = "workspace.manage"


_VIEWER_PERMS: frozenset[str] = frozenset(
    {
        Permission.AI_CHAT,
        Permission.AI_EXECUTION_READ,
        Permission.DASHBOARD_READ,
        Permission.DASHBOARD_VALIDATE,
        Permission.DASHBOARD_PREVIEW,
        Permission.WIDGET_READ,
        Permission.DEVICE_READ,
        Permission.GATEWAY_READ,
        Permission.DATASOURCE_READ,
        Permission.TELEMETRY_READ,
        Permission.ANALYTICS_READ,
        Permission.ANALYTICS_EXECUTE,
        Permission.ANOMALY_READ,
        Permission.ANOMALY_EXECUTE,
        Permission.MONITORING_READ,
        Permission.REPORT_READ,
        Permission.WORKFLOW_READ,
        Permission.WORKFLOW_VALIDATE,
        Permission.APPROVAL_READ,
    }
)

_EDITOR_PERMS: frozenset[str] = _VIEWER_PERMS | frozenset(
    {
        Permission.DASHBOARD_CREATE,
        Permission.DASHBOARD_WRITE,
        Permission.TELEMETRY_INGEST,
        Permission.REPORT_CREATE,
        Permission.REPORT_EXPORT,
        Permission.WORKFLOW_CREATE,
        Permission.WORKFLOW_UPDATE,
    }
)

_ADMIN_PERMS: frozenset[str] = _EDITOR_PERMS | frozenset(
    {
        Permission.AI_AUDIT_READ,
        Permission.DASHBOARD_DELETE,
        Permission.DEVICE_WRITE,
        Permission.DEVICE_DELETE,
        Permission.DATASOURCE_WRITE,
        Permission.ANOMALY_WRITE,
        Permission.WORKFLOW_ACTIVATE,
        Permission.WORKFLOW_DEACTIVATE,
        Permission.NOTIFICATION_SEND,
        Permission.PROMPT_MANAGE,
        Permission.WORKSPACE_MANAGE,
    }
)

_OWNER_PERMS: frozenset[str] = _ADMIN_PERMS

ROLE_PERMISSIONS: dict[WorkspaceRole, frozenset[str]] = {
    WorkspaceRole.VIEWER: _VIEWER_PERMS,
    WorkspaceRole.EDITOR: _EDITOR_PERMS,
    WorkspaceRole.ADMIN: _ADMIN_PERMS,
    WorkspaceRole.OWNER: _OWNER_PERMS,
}


def get_effective_permissions(
    role: str, custom_permissions: Iterable[str] | None = None
) -> frozenset[str]:
    base = ROLE_PERMISSIONS.get(WorkspaceRole(role), frozenset())
    if not custom_permissions:
        return base
    return base | frozenset(custom_permissions)


def has_permissions(
    role: str,
    required: Iterable[str],
    custom_permissions: Iterable[str] | None = None,
) -> bool:
    effective = get_effective_permissions(role, custom_permissions)
    return set(required).issubset(effective)
