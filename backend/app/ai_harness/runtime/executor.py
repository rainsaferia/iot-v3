import asyncio
import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from app.ai_harness.context.memory_manager import InMemoryMemoryManager, MemoryManager
from app.ai_harness.knowledge import KnowledgeRetriever, format_as_untrusted_context
from app.ai_harness.prompt_engine.prompt_assembler import (
    PromptAssembler,
    wrap_untrusted_data,
)
from app.ai_harness.providers.base import LLMMessage, LLMProviderError
from app.ai_harness.providers.gateway import ModelGateway
from app.ai_harness.registry.agent_registry import AgentRegistry
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.runtime.event_bus import ExecutionEventBus
from app.ai_harness.runtime.intent_router import IntentRouter
from app.ai_harness.schemas.agent import AgentResponse
from app.ai_harness.schemas.execution import ExecutionRecord
from app.ai_harness.schemas.tool import ToolExecutionContext
from app.ai_harness.tools.tool_executor import ToolExecutor


class ExecutionStore:
    """Workspace-scoped in-memory execution & conversation store for MVP runtime."""

    def __init__(self) -> None:
        self._executions: dict[UUID, ExecutionRecord] = {}

    def save(self, record: ExecutionRecord) -> None:
        self._executions[record.execution_id] = record

    def get(self, workspace_id: UUID, execution_id: UUID) -> ExecutionRecord | None:
        rec = self._executions.get(execution_id)
        if rec is None or rec.workspace_id != workspace_id:
            return None
        return rec

    def list_for_workspace(self, workspace_id: UUID, limit: int = 50) -> list[ExecutionRecord]:
        items = [r for r in self._executions.values() if r.workspace_id == workspace_id]
        items.sort(key=lambda r: r.started_at, reverse=True)
        return items[:limit]


class AgentRuntime:
    """Bounded, policy-enforced execution runtime for ZORIVA logical agents."""

    def __init__(
        self,
        model_gateway: ModelGateway,
        agent_registry: AgentRegistry,
        tool_registry: ToolRegistry,
        tool_executor: ToolExecutor,
        prompt_assembler: PromptAssembler | None = None,
        memory_manager: MemoryManager | None = None,
        event_bus: ExecutionEventBus | None = None,
        execution_store: ExecutionStore | None = None,
        knowledge_retriever: KnowledgeRetriever | None = None,
    ) -> None:
        self.model_gateway = model_gateway
        self.agent_registry = agent_registry
        self.intent_router = IntentRouter(agent_registry)
        self.tool_registry = tool_registry
        self.tool_executor = tool_executor
        self.prompt_assembler = prompt_assembler or PromptAssembler()
        self.memory_manager = memory_manager or InMemoryMemoryManager()
        self.event_bus = event_bus or ExecutionEventBus()
        self.execution_store = execution_store or ExecutionStore()
        self.knowledge_retriever = knowledge_retriever

    @staticmethod
    def _parse_agent_response(raw_content: str, agent_id: str) -> AgentResponse:
        try:
            parsed = json.loads(raw_content)
            if isinstance(parsed, dict):
                return AgentResponse(
                    outcome=parsed.get("outcome", "success"),
                    agent_id=agent_id,
                    summary=str(parsed.get("summary") or raw_content),
                    findings=list(parsed.get("findings") or []),
                    evidence=list(parsed.get("evidence") or []),
                    recommendations=list(parsed.get("recommendations") or []),
                    limitations=list(parsed.get("limitations") or []),
                    requires_approval=bool(parsed.get("requires_approval", False)),
                    data=dict(parsed.get("data") or {}),
                )
        except json.JSONDecodeError:
            pass
        return AgentResponse(outcome="success", agent_id=agent_id, summary=raw_content)

    async def execute(
        self,
        workspace_id: UUID,
        user_id: UUID,
        user_permissions: frozenset[str],
        message: str,
        conversation_id: UUID | None = None,
        task_context: dict[str, Any] | None = None,
        explicit_agent_id: str | None = None,
    ) -> ExecutionRecord:
        exec_id = uuid4()
        conv_id = conversation_id or uuid4()
        started_at = datetime.now(UTC)
        agent = self.intent_router.route(message, explicit_agent_id=explicit_agent_id)

        record = ExecutionRecord(
            execution_id=exec_id,
            workspace_id=workspace_id,
            user_id=user_id,
            conversation_id=conv_id,
            agent_id=agent.agent_id,
            input_message=message,
            status="RUNNING",
            started_at=started_at,
        )
        self.execution_store.save(record)

        await self.event_bus.publish(
            exec_id,
            "execution.started",
            {
                "execution_id": str(exec_id),
                "agent_id": agent.agent_id,
                "agent_name": agent.name,
                "status": "RUNNING",
            },
        )

        try:
            return await asyncio.wait_for(
                self._run_loop(
                    record=record,
                    agent=agent,
                    workspace_id=workspace_id,
                    user_id=user_id,
                    user_permissions=user_permissions,
                    conversation_id=conv_id,
                    message=message,
                    task_context=task_context,
                ),
                timeout=agent.timeout_seconds,
            )
        except TimeoutError:
            record.status = "TIMED_OUT"
            record.outcome = "failed"
            record.error_code = "EXECUTION_TIMEOUT"
            record.error_message = f"Execution exceeded {agent.timeout_seconds}s timeout."
            record.completed_at = datetime.now(UTC)
            self.execution_store.save(record)
            await self.event_bus.publish(
                exec_id,
                "execution.failed",
                {
                    "execution_id": str(exec_id),
                    "status": "TIMED_OUT",
                    "error_code": "EXECUTION_TIMEOUT",
                    "message": record.error_message,
                },
            )
            return record

    async def _run_loop(
        self,
        record: ExecutionRecord,
        agent: Any,
        workspace_id: UUID,
        user_id: UUID,
        user_permissions: frozenset[str],
        conversation_id: UUID,
        message: str,
        task_context: dict[str, Any] | None,
    ) -> ExecutionRecord:
        exec_id = record.execution_id
        mem_bundle = await self.memory_manager.load_context(
            workspace_id=workspace_id,
            user_id=user_id,
            conversation_id=conversation_id,
            query=message,
        )
        await self.event_bus.publish(
            exec_id,
            "step.context_loaded",
            {
                "execution_id": str(exec_id),
                "summary": {
                    "recent_messages": len(mem_bundle.recent_messages),
                    "preferences_count": len(mem_bundle.preferences),
                },
            },
        )

        knowledge_context: str | None = None
        if self.knowledge_retriever is not None:
            snippets = await self.knowledge_retriever.retrieve(workspace_id, message, top_k=3)
            if snippets:
                knowledge_context, _ = format_as_untrusted_context(snippets)

        mem_bundle_ctx: dict[str, Any] = {
            "conversation_summary": mem_bundle.conversation_summary,
            "preferences": mem_bundle.preferences,
        }
        if knowledge_context is not None:
            mem_bundle_ctx["knowledge_context"] = knowledge_context

        llm_messages = self.prompt_assembler.assemble(
            agent_slug=agent.slug,
            workspace_id=workspace_id,
            user_id=user_id,
            user_message=message,
            task_context={**(mem_bundle.task_context or {}), **(task_context or {})},
            memory_context=mem_bundle_ctx,
            recent_messages=mem_bundle.recent_messages,
        )
        available_tools = self.tool_registry.export_llm_tools(agent.agent_id)
        tool_ctx = ToolExecutionContext(
            execution_id=exec_id,
            user_id=user_id,
            workspace_id=workspace_id,
            agent_id=agent.agent_id,
            user_permissions=user_permissions,
        )

        tool_calls_used = 0
        for _iteration in range(agent.max_iterations):
            try:
                llm_resp = await self.model_gateway.generate(
                    messages=llm_messages,
                    tools=available_tools or None,
                )
            except LLMProviderError as exc:
                record.status = "FAILED"
                record.outcome = "failed"
                record.error_code = exc.code
                record.error_message = exc.message
                record.completed_at = datetime.now(UTC)
                self.execution_store.save(record)
                await self.event_bus.publish(
                    exec_id,
                    "execution.failed",
                    {
                        "execution_id": str(exec_id),
                        "status": "FAILED",
                        "error_code": exc.code,
                        "message": exc.message,
                    },
                )
                return record

            if not llm_resp.tool_calls:
                parsed_resp = self._parse_agent_response(llm_resp.content, agent.agent_id)
                record.status = "COMPLETED"
                record.outcome = parsed_resp.outcome
                record.response = parsed_resp
                record.completed_at = datetime.now(UTC)
                self.execution_store.save(record)
                await self.event_bus.publish(
                    exec_id,
                    "execution.completed",
                    {
                        "execution_id": str(exec_id),
                        "status": "COMPLETED",
                        "outcome": parsed_resp.outcome,
                        "response": parsed_resp.model_dump(mode="json"),
                    },
                )
                return record

            llm_messages.append(LLMMessage(role="assistant", content=llm_resp.content or ""))
            for tc in llm_resp.tool_calls:
                if tool_calls_used >= agent.max_tool_calls:
                    record.status = "FAILED"
                    record.outcome = "partial"
                    record.error_code = "MAX_TOOL_CALLS_REACHED"
                    record.error_message = f"Exceeded max_tool_calls ({agent.max_tool_calls})."
                    record.completed_at = datetime.now(UTC)
                    self.execution_store.save(record)
                    await self.event_bus.publish(
                        exec_id,
                        "execution.failed",
                        {
                            "execution_id": str(exec_id),
                            "status": "FAILED",
                            "error_code": "MAX_TOOL_CALLS_REACHED",
                            "message": record.error_message,
                        },
                    )
                    return record

                tool_calls_used += 1
                await self.event_bus.publish(
                    exec_id,
                    "tool.started",
                    {"execution_id": str(exec_id), "tool_name": tc.name, "step": tool_calls_used},
                )

                tool_result = await self.tool_executor.execute(tc.name, tc.arguments, tool_ctx)
                record.tool_calls.append(
                    {
                        "tool_id": tool_result.tool_id,
                        "tool_name": tool_result.tool_name,
                        "status": tool_result.status,
                    }
                )
                await self.event_bus.publish(
                    exec_id,
                    "tool.completed",
                    {
                        "execution_id": str(exec_id),
                        "tool_id": tool_result.tool_id,
                        "tool_name": tool_result.tool_name,
                        "status": tool_result.status,
                    },
                )

                if tool_result.status == "WAITING_APPROVAL":
                    record.status = "WAITING_APPROVAL"
                    record.response = AgentResponse(
                        outcome="success",
                        agent_id=agent.agent_id,
                        summary=f"Action '{tool_result.tool_name}' requires human approval.",
                        requires_approval=True,
                        data=tool_result.data or {},
                    )
                    self.execution_store.save(record)
                    await self.event_bus.publish(
                        exec_id,
                        "approval.required",
                        {
                            "execution_id": str(exec_id),
                            "tool_id": tool_result.tool_id,
                            "tool_name": tool_result.tool_name,
                            "action_summary": f"Execute {tool_result.tool_name}",
                        },
                    )
                    return record

                wrapped_result, _ = wrap_untrusted_data(
                    f"tool:{tool_result.tool_name}",
                    tool_result.model_dump(mode="json"),
                )
                llm_messages.append(
                    LLMMessage(
                        role="tool",
                        tool_call_id=tc.id,
                        name=tc.name,
                        content=wrapped_result,
                    )
                )

        record.status = "FAILED"
        record.outcome = "partial"
        record.error_code = "MAX_ITERATIONS_REACHED"
        record.error_message = f"Exceeded max_iterations ({agent.max_iterations})."
        record.completed_at = datetime.now(UTC)
        self.execution_store.save(record)
        await self.event_bus.publish(
            exec_id,
            "execution.failed",
            {
                "execution_id": str(exec_id),
                "status": "FAILED",
                "error_code": "MAX_ITERATIONS_REACHED",
                "message": record.error_message,
            },
        )
        return record
