from typing import Any

from app.ai_harness.schemas.tool import ToolDefinition


class ToolRegistry:
    """Centralized registry for authorized ZORIVA AI Harness tools (TOOL-004 §4)."""

    def __init__(self) -> None:
        self._by_id: dict[str, ToolDefinition] = {}
        self._by_name: dict[str, ToolDefinition] = {}

    def register(self, definition: ToolDefinition) -> None:
        if definition.tool_id in self._by_id:
            raise ValueError(f"Duplicate tool_id: {definition.tool_id}")
        if definition.name in self._by_name:
            raise ValueError(f"Duplicate tool name: {definition.name}")
        self._by_id[definition.tool_id] = definition
        self._by_name[definition.name] = definition

    def get_by_id(self, tool_id: str) -> ToolDefinition | None:
        return self._by_id.get(tool_id)

    def get_by_name(self, name: str) -> ToolDefinition | None:
        return self._by_name.get(name)

    def resolve(self, name_or_id: str) -> ToolDefinition | None:
        return self._by_name.get(name_or_id) or self._by_id.get(name_or_id)

    def list_for_agent(self, agent_id: str, include_disabled: bool = False) -> list[ToolDefinition]:
        return [
            t
            for t in self._by_id.values()
            if agent_id in t.agent_access and (include_disabled or t.enabled)
        ]

    def export_llm_tools(self, agent_id: str) -> list[dict[str, Any]]:
        """Export OpenAI-compatible function-calling tool schemas for an agent."""
        exported: list[dict[str, Any]] = []
        for t in self.list_for_agent(agent_id):
            exported.append(
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.input_schema.model_json_schema(),
                    },
                }
            )
        return exported
