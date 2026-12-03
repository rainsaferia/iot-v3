import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import ValidationError

from app.ai_harness.observability.redactor import redact_secrets
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.schemas.tool import (
    ToolError,
    ToolExecutionContext,
    ToolMetadata,
    ToolResult,
)

AuditCallback = Callable[[dict[str, Any]], Awaitable[None]]


def _count_records(data: dict[str, Any]) -> int:
    for key in ("items", "records", "anomalies", "rules"):
        val = data.get(key)
        if isinstance(val, list):
            return len(val)
    return 1 if data else 0


class ToolExecutor:
    """Single controlled gateway between AI Agents and Domain Services (TOOL-004 §13)."""

    def __init__(
        self,
        registry: ToolRegistry,
        audit_callback: AuditCallback | None = None,
    ) -> None:
        self.registry = registry
        self.audit_callback = audit_callback

    async def _record_audit(
        self,
        tool_id: str,
        tool_name: str,
        context: ToolExecutionContext,
        arguments: dict[str, Any],
        status: str,
        duration_ms: int,
        records_returned: int = 0,
        error_code: str | None = None,
    ) -> None:
        if self.audit_callback is None:
            return
        await self.audit_callback(
            {
                "execution_id": str(context.execution_id),
                "workspace_id": str(context.workspace_id),
                "user_id": str(context.user_id),
                "agent_id": context.agent_id,
                "tool_id": tool_id,
                "tool_name": tool_name,
                "sanitized_arguments": redact_secrets(arguments),
                "status": status,
                "duration_ms": duration_ms,
                "records_returned": records_returned,
                "error_code": error_code,
            }
        )

    async def execute(
        self,
        tool_name_or_id: str,
        arguments: dict[str, Any],
        context: ToolExecutionContext,
    ) -> ToolResult:
        started = time.perf_counter()
        definition = self.registry.resolve(tool_name_or_id)

        if definition is None:
            elapsed = int((time.perf_counter() - started) * 1000)
            await self._record_audit(
                tool_id=tool_name_or_id,
                tool_name=tool_name_or_id,
                context=context,
                arguments=arguments,
                status="REJECTED",
                duration_ms=elapsed,
                error_code="TOOL_NOT_FOUND",
            )
            return ToolResult(
                tool_id=tool_name_or_id,
                tool_name=tool_name_or_id,
                status="REJECTED",
                error=ToolError(
                    code="TOOL_NOT_FOUND",
                    message=f"Tool '{tool_name_or_id}' is not registered.",
                ),
            )

        if not definition.enabled:
            elapsed = int((time.perf_counter() - started) * 1000)
            await self._record_audit(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                context=context,
                arguments=arguments,
                status="REJECTED",
                duration_ms=elapsed,
                error_code="TOOL_DISABLED",
            )
            return ToolResult(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                status="REJECTED",
                error=ToolError(code="TOOL_DISABLED", message="Tool is currently disabled."),
            )

        if context.agent_id not in definition.agent_access:
            elapsed = int((time.perf_counter() - started) * 1000)
            await self._record_audit(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                context=context,
                arguments=arguments,
                status="REJECTED",
                duration_ms=elapsed,
                error_code="TOOL_NOT_ALLOWED",
            )
            return ToolResult(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                status="REJECTED",
                error=ToolError(
                    code="TOOL_NOT_ALLOWED",
                    message=f"Agent '{context.agent_id}' is not allowed to invoke '{definition.name}'.",
                ),
            )

        try:
            validated_input = definition.input_schema.model_validate(arguments)
        except ValidationError as exc:
            elapsed = int((time.perf_counter() - started) * 1000)
            await self._record_audit(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                context=context,
                arguments=arguments,
                status="FAILED",
                duration_ms=elapsed,
                error_code="TOOL_INVALID_INPUT",
            )
            return ToolResult(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                status="FAILED",
                error=ToolError(
                    code="TOOL_INVALID_INPUT",
                    message="Tool input validation failed.",
                    details={"errors": exc.errors()},
                ),
            )

        # RBAC Permission Intersection (SEC-008 §3.2)
        if not set(definition.required_permissions).issubset(context.user_permissions):
            elapsed = int((time.perf_counter() - started) * 1000)
            await self._record_audit(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                context=context,
                arguments=arguments,
                status="REJECTED",
                duration_ms=elapsed,
                error_code="TOOL_PERMISSION_DENIED",
            )
            return ToolResult(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                status="REJECTED",
                error=ToolError(
                    code="TOOL_PERMISSION_DENIED",
                    message="User lacks required permissions for this tool.",
                ),
            )

        # Approval Gate (TOOL-004 §2.3) — do NOT execute handler before approval
        if definition.requires_approval:
            elapsed = int((time.perf_counter() - started) * 1000)
            await self._record_audit(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                context=context,
                arguments=arguments,
                status="WAITING_APPROVAL",
                duration_ms=elapsed,
                error_code="TOOL_APPROVAL_REQUIRED",
            )
            return ToolResult(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                status="WAITING_APPROVAL",
                data={"pending_arguments": redact_secrets(validated_input.model_dump(mode="json"))},
                error=ToolError(
                    code="TOOL_APPROVAL_REQUIRED",
                    message="Action requires human approval before execution.",
                ),
            )

        try:
            raw_output = await asyncio.wait_for(
                definition.handler(validated_input, context),
                timeout=definition.timeout_seconds,
            )
        except TimeoutError:
            elapsed = int((time.perf_counter() - started) * 1000)
            await self._record_audit(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                context=context,
                arguments=arguments,
                status="TIMED_OUT",
                duration_ms=elapsed,
                error_code="TOOL_TIMEOUT",
            )
            return ToolResult(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                status="TIMED_OUT",
                error=ToolError(
                    code="TOOL_TIMEOUT",
                    message=f"Tool execution exceeded {definition.timeout_seconds}s timeout.",
                    retryable=True,
                ),
            )
        except Exception as exc:
            elapsed = int((time.perf_counter() - started) * 1000)
            await self._record_audit(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                context=context,
                arguments=arguments,
                status="FAILED",
                duration_ms=elapsed,
                error_code="TOOL_EXECUTION_FAILED",
            )
            return ToolResult(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                status="FAILED",
                error=ToolError(
                    code="TOOL_EXECUTION_FAILED",
                    message=str(exc),
                ),
            )

        try:
            validated_output = definition.output_schema.model_validate(raw_output)
        except ValidationError as exc:
            elapsed = int((time.perf_counter() - started) * 1000)
            await self._record_audit(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                context=context,
                arguments=arguments,
                status="FAILED",
                duration_ms=elapsed,
                error_code="TOOL_INVALID_OUTPUT",
            )
            return ToolResult(
                tool_id=definition.tool_id,
                tool_name=definition.name,
                status="FAILED",
                error=ToolError(
                    code="TOOL_INVALID_OUTPUT",
                    message="Tool output validation failed.",
                    details={"errors": exc.errors()},
                ),
            )

        out_dict = validated_output.model_dump(mode="json")
        elapsed = int((time.perf_counter() - started) * 1000)
        rec_count = _count_records(out_dict)
        await self._record_audit(
            tool_id=definition.tool_id,
            tool_name=definition.name,
            context=context,
            arguments=arguments,
            status="SUCCESS",
            duration_ms=elapsed,
            records_returned=rec_count,
        )
        return ToolResult(
            tool_id=definition.tool_id,
            tool_name=definition.name,
            status="SUCCESS",
            data=out_dict,
            metadata=ToolMetadata(execution_time_ms=elapsed, records_returned=rec_count),
        )
