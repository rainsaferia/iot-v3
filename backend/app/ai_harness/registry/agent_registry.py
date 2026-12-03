from app.ai_harness.schemas.agent import AgentDefinition
from app.infrastructure.database.seeds.ai_catalog import CANONICAL_AGENTS


class AgentRegistry:
    """Centralized registry of ZORIVA logical agents (AGT-001..AGT-006)."""

    def __init__(self, preload_canonical: bool = True) -> None:
        self._by_id: dict[str, AgentDefinition] = {}
        self._by_slug: dict[str, AgentDefinition] = {}
        if preload_canonical:
            for raw in CANONICAL_AGENTS:
                policy = raw.get("execution_policy", {})
                self.register(
                    AgentDefinition(
                        agent_id=raw["agent_id"],
                        slug=raw["slug"],
                        name=raw["name"],
                        description=raw["description"],
                        risk_level=raw["risk_level"],
                        max_iterations=int(policy.get("max_iterations", 5)),
                        max_tool_calls=int(policy.get("max_tool_calls", 10)),
                        timeout_seconds=int(policy.get("timeout_seconds", 60)),
                    )
                )

    def register(self, agent: AgentDefinition) -> None:
        self._by_id[agent.agent_id] = agent
        self._by_slug[agent.slug] = agent

    def get(self, agent_id_or_slug: str) -> AgentDefinition | None:
        return self._by_id.get(agent_id_or_slug) or self._by_slug.get(agent_id_or_slug)

    def list_all(self) -> list[AgentDefinition]:
        return list(self._by_id.values())
