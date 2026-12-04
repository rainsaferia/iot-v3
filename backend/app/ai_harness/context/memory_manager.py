import json
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_harness.observability.redactor import redact_secrets
from app.infrastructure.database.models.ai_harness import (
    AgentMemory,
    Conversation,
    ConversationMessage,
)

ALLOWED_PREFERENCE_KEYS: frozenset[str] = frozenset(
    {
        "preferred_temperature_unit",
        "preferred_timezone",
        "preferred_chart_style",
        "preferred_report_language",
        "default_time_range",
    }
)


class RetrievedMemoryBundle(BaseModel):
    conversation_summary: str | None = None
    recent_messages: list[dict[str, Any]] = Field(default_factory=list)
    task_context: dict[str, Any] = Field(default_factory=dict)
    preferences: dict[str, Any] = Field(default_factory=dict)
    knowledge_snippets: list[dict[str, Any]] = Field(default_factory=list)


def sanitize_memory_value(value: Any, max_bytes: int = 4096) -> Any:
    """Redact secrets and enforce 4 KB memory entry size cap (MEM-009 §4)."""
    cleaned = redact_secrets(value)
    encoded = json.dumps(cleaned, ensure_ascii=False, default=str).encode("utf-8")
    if len(encoded) > max_bytes:
        raise ValueError(f"Memory payload exceeds {max_bytes} bytes cap.")
    return cleaned


def summarize_older_turns(
    messages: list[dict[str, str]], keep_recent: int = 12
) -> tuple[str | None, list[dict[str, str]]]:
    """Deterministically summarize older conversation turns when exceeding keep_recent."""
    if len(messages) <= keep_recent:
        return None, messages
    older = messages[:-keep_recent]
    recent = messages[-keep_recent:]
    snippets = [f"{m.get('role', 'user')}: {m.get('content', '')[:80]}" for m in older[-6:]]
    summary = "Earlier conversation summary: " + " | ".join(snippets)
    return summary[:1200], recent


class MemoryManager(Protocol):
    async def load_context(
        self,
        workspace_id: UUID,
        user_id: UUID,
        conversation_id: UUID | None,
        query: str,
        max_tokens: int = 2048,
    ) -> RetrievedMemoryBundle: ...

    async def update_task_memory(
        self,
        workspace_id: UUID,
        user_id: UUID,
        conversation_id: UUID,
        updates: dict[str, Any],
    ) -> None: ...

    async def upsert_preference(
        self,
        workspace_id: UUID,
        user_id: UUID,
        key: str,
        value: Any,
        source: str,
    ) -> None: ...


class InMemoryMemoryManager:
    """Stateless/in-memory MemoryManager implementation for unit tests and local fallback."""

    def __init__(self) -> None:
        self._conversations: dict[tuple[UUID, UUID], list[dict[str, str]]] = {}
        self._task_memory: dict[tuple[UUID, UUID, UUID], dict[str, Any]] = {}
        self._preferences: dict[tuple[UUID, UUID], dict[str, Any]] = {}

    def append_message(
        self, workspace_id: UUID, conversation_id: UUID, role: str, content: str
    ) -> None:
        self._conversations.setdefault((workspace_id, conversation_id), []).append(
            {"role": role, "content": content}
        )

    async def load_context(
        self,
        workspace_id: UUID,
        user_id: UUID,
        conversation_id: UUID | None,
        query: str,
        max_tokens: int = 2048,
    ) -> RetrievedMemoryBundle:
        msgs = (
            self._conversations.get((workspace_id, conversation_id), [])
            if conversation_id
            else []
        )
        summary, recent = summarize_older_turns(msgs, keep_recent=12)
        task_ctx = (
            self._task_memory.get((workspace_id, user_id, conversation_id), {})
            if conversation_id
            else {}
        )
        prefs = dict(self._preferences.get((workspace_id, user_id), {}))
        return RetrievedMemoryBundle(
            conversation_summary=summary,
            recent_messages=recent,
            task_context=task_ctx,
            preferences=prefs,
        )

    async def update_task_memory(
        self,
        workspace_id: UUID,
        user_id: UUID,
        conversation_id: UUID,
        updates: dict[str, Any],
    ) -> None:
        cleaned = sanitize_memory_value(updates)
        key = (workspace_id, user_id, conversation_id)
        existing = self._task_memory.setdefault(key, {})
        existing.update(cleaned)

    async def upsert_preference(
        self,
        workspace_id: UUID,
        user_id: UUID,
        key: str,
        value: Any,
        source: str,
    ) -> None:
        if key not in ALLOWED_PREFERENCE_KEYS:
            raise ValueError(f"Preference key '{key}' is not allowlisted.")
        cleaned = sanitize_memory_value({"value": value})["value"]
        self._preferences.setdefault((workspace_id, user_id), {})[key] = cleaned


class PostgresMemoryManager:
    """PostgreSQL-backed 3-tier MemoryManager (MEM-009 §3)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def append_message(
        self,
        workspace_id: UUID,
        conversation_id: UUID,
        role: str,
        content: str,
        execution_id: UUID | None = None,
    ) -> ConversationMessage:
        cleaned = redact_secrets({"content": content})["content"]
        row = ConversationMessage(
            conversation_id=conversation_id,
            workspace_id=workspace_id,
            role=role,
            content=str(cleaned),
            execution_id=execution_id,
        )
        self.session.add(row)
        await self.session.commit()
        return row

    async def load_context(
        self,
        workspace_id: UUID,
        user_id: UUID,
        conversation_id: UUID | None,
        query: str,
        max_tokens: int = 2048,
    ) -> RetrievedMemoryBundle:
        summary: str | None = None
        recent_messages: list[dict[str, Any]] = []
        task_context: dict[str, Any] = {}

        if conversation_id is not None:
            conv_res = await self.session.execute(
                select(Conversation).where(
                    Conversation.id == conversation_id,
                    Conversation.workspace_id == workspace_id,
                    Conversation.user_id == user_id,
                )
            )
            conv = conv_res.scalar_one_or_none()
            if conv is not None:
                summary = conv.summary
                task_context = dict(conv.active_context or {})
                msg_res = await self.session.execute(
                    select(ConversationMessage)
                    .where(
                        ConversationMessage.conversation_id == conversation_id,
                        ConversationMessage.workspace_id == workspace_id,
                    )
                    .order_by(ConversationMessage.created_at.desc())
                    .limit(12)
                )
                rows = list(reversed(msg_res.scalars().all()))
                recent_messages = [{"role": r.role, "content": r.content} for r in rows]

        now = datetime.now(UTC)
        pref_res = await self.session.execute(
            select(AgentMemory).where(
                AgentMemory.workspace_id == workspace_id,
                AgentMemory.user_id == user_id,
                AgentMemory.memory_type == "PREFERENCE",
                (AgentMemory.expires_at.is_(None)) | (AgentMemory.expires_at > now),
            )
        )
        prefs = {row.memory_key: row.memory_value for row in pref_res.scalars().all()}

        return RetrievedMemoryBundle(
            conversation_summary=summary,
            recent_messages=recent_messages,
            task_context=task_context,
            preferences=prefs,
        )

    async def update_task_memory(
        self,
        workspace_id: UUID,
        user_id: UUID,
        conversation_id: UUID,
        updates: dict[str, Any],
    ) -> None:
        cleaned = sanitize_memory_value(updates)
        now = datetime.now(UTC)
        stmt = (
            insert(AgentMemory)
            .values(
                workspace_id=workspace_id,
                user_id=user_id,
                memory_type="TASK",
                memory_key=f"conv:{conversation_id}",
                memory_value=cleaned,
                source="agent_runtime",
                expires_at=now + timedelta(hours=24),
            )
            .on_conflict_do_update(
                constraint="uq_agent_memories_key",
                set_={"memory_value": cleaned, "expires_at": now + timedelta(hours=24)},
            )
        )
        await self.session.execute(stmt)
        await self.session.commit()

    async def upsert_preference(
        self,
        workspace_id: UUID,
        user_id: UUID,
        key: str,
        value: Any,
        source: str,
    ) -> None:
        if key not in ALLOWED_PREFERENCE_KEYS:
            raise ValueError(f"Preference key '{key}' is not allowlisted.")
        cleaned = sanitize_memory_value({"value": value})["value"]
        stmt = (
            insert(AgentMemory)
            .values(
                workspace_id=workspace_id,
                user_id=user_id,
                memory_type="PREFERENCE",
                memory_key=key,
                memory_value={"value": cleaned},
                source=source,
            )
            .on_conflict_do_update(
                constraint="uq_agent_memories_key",
                set_={"memory_value": {"value": cleaned}, "source": source},
            )
        )
        await self.session.execute(stmt)
        await self.session.commit()
