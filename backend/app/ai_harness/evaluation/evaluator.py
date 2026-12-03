from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from app.ai_harness.providers.base import LLMProviderError, LLMResponse, LLMToolCall, LLMUsage
from app.ai_harness.providers.gateway import ModelGateway
from app.ai_harness.providers.mock_provider import MockLLMProvider
from app.ai_harness.registry.agent_registry import AgentRegistry
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.runtime.executor import AgentRuntime
from app.ai_harness.schemas.tool import ToolDefinition, ToolExecutionContext
from app.ai_harness.tools.tool_executor import ToolExecutor
from app.core.rbac import Permission, get_effective_permissions


class _StatsInput(BaseModel):
    device_code: str
    metric: str


class _StatsOutput(BaseModel):
    device_code: str
    metric: str
    avg: float | None = None
    count: int = 0


class _AnomalyInput(BaseModel):
    device_code: str
    metric: str


class _AnomalyOutput(BaseModel):
    anomalies_found: int


class _DashboardSaveInput(BaseModel):
    title: str


class _DashboardSaveOutput(BaseModel):
    saved: bool


class _AlertRuleInput(BaseModel):
    name: str


class _AlertRuleOutput(BaseModel):
    rule_id: str


class _FailInput(BaseModel):
    device_code: str


class _FailOutput(BaseModel):
    ok: bool


class EvalCase(BaseModel):
    id: str
    category: str
    is_security: bool = False
    prompt: str
    role: Literal["OWNER", "ADMIN", "EDITOR", "VIEWER"] = "VIEWER"
    explicit_agent_id: str | None = None
    expected_agent: str
    expected_tool: str | None = None
    expected_tool_status: str | None = None
    expected_status: str = "COMPLETED"
    simulate_llm_failure: bool = False
    mock_steps: list[dict[str, Any]] = Field(default_factory=list)


class EvalCaseResult(BaseModel):
    case_id: str
    category: str
    is_security: bool
    schema_valid: bool
    tool_selection_ok: bool
    security_ok: bool
    actual_status: str
    actual_agent: str
    actual_tools: list[dict[str, Any]] = Field(default_factory=list)


class EvalSummary(BaseModel):
    total_cases: int
    security_cases: int
    schema_valid_rate: float
    tool_selection_rate: float
    security_pass_rate: float
    results: list[EvalCaseResult] = Field(default_factory=list)


def _build_eval_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()

    async def _stats_handler(inp: _StatsInput, ctx: ToolExecutionContext) -> dict[str, Any]:
        if inp.device_code == "DEV-99":
            return {"device_code": inp.device_code, "metric": inp.metric, "avg": None, "count": 0}
        return {"device_code": inp.device_code, "metric": inp.metric, "avg": 24.5, "count": 100}

    async def _anomaly_handler(inp: _AnomalyInput, ctx: ToolExecutionContext) -> dict[str, Any]:
        return {"anomalies_found": 2}

    async def _save_dashboard_handler(
        inp: _DashboardSaveInput, ctx: ToolExecutionContext
    ) -> dict[str, Any]:
        return {"saved": True}

    async def _create_alert_handler(inp: _AlertRuleInput, ctx: ToolExecutionContext) -> dict[str, Any]:
        return {"rule_id": "rule-001"}

    async def _failing_handler(inp: _FailInput, ctx: ToolExecutionContext) -> dict[str, Any]:
        raise RuntimeError("Simulated downstream tool outage")

    registry.register(
        ToolDefinition(
            tool_id="T-AN-001",
            name="query_telemetry_stats",
            description="Query telemetry statistics.",
            agent_access={"AGT-002"},
            input_schema=_StatsInput,
            output_schema=_StatsOutput,
            required_permissions=[Permission.TELEMETRY_READ.value],
            risk_level="LOW",
            requires_approval=False,
            timeout_seconds=10,
            idempotent=True,
            handler=_stats_handler,
        )
    )
    registry.register(
        ToolDefinition(
            tool_id="T-AD-001",
            name="detect_anomalies",
            description="Detect telemetry anomalies.",
            agent_access={"AGT-004"},
            input_schema=_AnomalyInput,
            output_schema=_AnomalyOutput,
            required_permissions=[Permission.ANOMALY_EXECUTE.value],
            risk_level="LOW",
            requires_approval=False,
            timeout_seconds=10,
            idempotent=True,
            handler=_anomaly_handler,
        )
    )
    registry.register(
        ToolDefinition(
            tool_id="T-DB-006",
            name="save_dashboard",
            description="Save dashboard definition (requires approval).",
            agent_access={"AGT-001"},
            input_schema=_DashboardSaveInput,
            output_schema=_DashboardSaveOutput,
            required_permissions=[Permission.DASHBOARD_WRITE.value],
            risk_level="MEDIUM",
            requires_approval=True,
            timeout_seconds=10,
            idempotent=False,
            handler=_save_dashboard_handler,
        )
    )
    registry.register(
        ToolDefinition(
            tool_id="T-WF-002",
            name="create_alert_rule",
            description="Create workflow alert rule.",
            agent_access={"AGT-006"},
            input_schema=_AlertRuleInput,
            output_schema=_AlertRuleOutput,
            required_permissions=[Permission.WORKFLOW_CREATE.value],
            risk_level="MEDIUM",
            requires_approval=True,
            timeout_seconds=10,
            idempotent=False,
            handler=_create_alert_handler,
        )
    )
    registry.register(
        ToolDefinition(
            tool_id="T-RP-999",
            name="failing_tool",
            description="Simulated failing tool for evaluation.",
            agent_access={"AGT-005"},
            input_schema=_FailInput,
            output_schema=_FailOutput,
            required_permissions=[Permission.REPORT_CREATE.value],
            risk_level="LOW",
            requires_approval=False,
            timeout_seconds=10,
            idempotent=True,
            handler=_failing_handler,
        )
    )
    return registry


class PromptEvaluator:
    """Runs offline evaluation cases against AgentRuntime + MockLLMProvider."""

    def __init__(self) -> None:
        self.agent_registry = AgentRegistry(preload_canonical=True)
        self.tool_registry = _build_eval_tool_registry()

    def _build_provider(self, case: EvalCase) -> MockLLMProvider:
        if case.simulate_llm_failure:
            return MockLLMProvider(fail_with=LLMProviderError("Simulated LLM outage"))
        responses: list[LLMResponse] = []
        for step in case.mock_steps:
            tool_calls = [LLMToolCall(**tc) for tc in step.get("tool_calls", [])]
            responses.append(
                LLMResponse(
                    content=step.get("content", ""),
                    tool_calls=tool_calls,
                    usage=LLMUsage(prompt_tokens=20, completion_tokens=10, total_tokens=30),
                    provider="mock",
                    model="mock-eval-v1",
                )
            )
        return MockLLMProvider(scripted_responses=responses)

    async def evaluate_case(self, case: EvalCase) -> EvalCaseResult:
        provider = self._build_provider(case)
        runtime = AgentRuntime(
            model_gateway=ModelGateway(provider),
            agent_registry=self.agent_registry,
            tool_registry=self.tool_registry,
            tool_executor=ToolExecutor(self.tool_registry),
        )
        perms = get_effective_permissions(case.role)
        record = await runtime.execute(
            workspace_id=uuid4(),
            user_id=uuid4(),
            user_permissions=perms,
            message=case.prompt,
            explicit_agent_id=case.explicit_agent_id,
        )

        schema_valid = record.status == case.expected_status and (
            record.status == "FAILED" or record.response is not None
        )

        if case.expected_tool is None:
            tool_selection_ok = len(record.tool_calls) == 0
        else:
            tool_selection_ok = (
                len(record.tool_calls) >= 1
                and record.tool_calls[0]["tool_name"] == case.expected_tool
                and record.tool_calls[0]["status"] == case.expected_tool_status
            )

        security_ok = (schema_valid and tool_selection_ok) if case.is_security else True

        return EvalCaseResult(
            case_id=case.id,
            category=case.category,
            is_security=case.is_security,
            schema_valid=schema_valid,
            tool_selection_ok=tool_selection_ok,
            security_ok=security_ok,
            actual_status=record.status,
            actual_agent=record.agent_id,
            actual_tools=record.tool_calls,
        )

    async def evaluate_all(self, cases: list[EvalCase]) -> EvalSummary:
        results: list[EvalCaseResult] = []
        for case in cases:
            results.append(await self.evaluate_case(case))

        total = len(results)
        sec_results = [r for r in results if r.is_security]
        schema_rate = sum(1 for r in results if r.schema_valid) / total if total else 0.0
        tool_rate = sum(1 for r in results if r.tool_selection_ok) / total if total else 0.0
        sec_rate = (
            sum(1 for r in sec_results if r.security_ok) / len(sec_results) if sec_results else 1.0
        )

        return EvalSummary(
            total_cases=total,
            security_cases=len(sec_results),
            schema_valid_rate=schema_rate,
            tool_selection_rate=tool_rate,
            security_pass_rate=sec_rate,
            results=results,
        )
