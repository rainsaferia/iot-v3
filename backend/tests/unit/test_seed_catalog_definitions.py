from app.core.rbac import Permission
from app.infrastructure.database.seeds.ai_catalog import CANONICAL_AGENTS, CANONICAL_TOOLS


def test_canonical_ai_catalog_has_6_agents_and_45_unique_tools():
    assert len(CANONICAL_AGENTS) == 6
    assert len(CANONICAL_TOOLS) == 45

    agent_ids = {a["agent_id"] for a in CANONICAL_AGENTS}
    assert agent_ids == {"AGT-001", "AGT-002", "AGT-003", "AGT-004", "AGT-005", "AGT-006"}

    tool_ids = [t["tool_id"] for t in CANONICAL_TOOLS]
    tool_names = [t["name"] for t in CANONICAL_TOOLS]
    assert len(set(tool_ids)) == 45, "Duplicate tool_id found"
    assert len(set(tool_names)) == 45, "Duplicate tool name found"

    # Verify duplicate list_devices resolution from Doc 00 §3.2
    assert "list_dashboard_devices" in tool_names
    assert "list_monitored_devices" in tool_names
    assert "list_devices" not in tool_names

    valid_permissions = {p.value for p in Permission}
    for tool in CANONICAL_TOOLS:
        assert tool["agent_id"] in agent_ids
        for perm in tool["required_permissions"]:
            assert perm in valid_permissions, f"Unknown permission '{perm}' on {tool['tool_id']}"
