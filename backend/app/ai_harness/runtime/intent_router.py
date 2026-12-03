from app.ai_harness.registry.agent_registry import AgentRegistry
from app.ai_harness.schemas.agent import AgentDefinition
from app.core.exceptions import AppError

_ROUTING_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("AGT-001", ("dashboard", "widget", "chart", "layout", "gauge", "panel")),
    ("AGT-003", ("offline", "online", "heartbeat", "gateway", "last seen", "device status", "health")),
    ("AGT-004", ("anomaly", "anomali", "spike", "outlier", "zscore", "z-score", "iqr", "abnormal")),
    ("AGT-005", ("report", "laporan", "summary", "ringkas", "export", "executive", "daily", "weekly")),
    ("AGT-006", ("workflow", "alert", "notify", "notifikasi", "automation", "trigger", "email")),
)


class IntentRouter:
    """Deterministic intent-to-agent router (AGENT-003 §2.2)."""

    def __init__(self, registry: AgentRegistry) -> None:
        self.registry = registry

    def route(self, message: str, explicit_agent_id: str | None = None) -> AgentDefinition:
        if explicit_agent_id:
            agent = self.registry.get(explicit_agent_id)
            if agent is None or not agent.enabled:
                raise AppError(
                    code="AGENT_NOT_AVAILABLE",
                    message=f"Agent '{explicit_agent_id}' is not registered or disabled.",
                    status_code=400,
                )
            return agent

        lowered = message.lower()
        for agent_id, keywords in _ROUTING_RULES:
            if any(kw in lowered for kw in keywords):
                agent = self.registry.get(agent_id)
                if agent and agent.enabled:
                    return agent

        default_agent = self.registry.get("AGT-002")
        if default_agent is None or not default_agent.enabled:
            raise AppError(
                code="AGENT_NOT_AVAILABLE",
                message="Default Data Analyst Agent (AGT-002) is unavailable.",
                status_code=503,
            )
        return default_agent
