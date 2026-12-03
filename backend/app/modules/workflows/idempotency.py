import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from app.core.exceptions import AppError


def compute_idempotency_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass
class _IdempotencyEntry:
    payload_hash: str
    result: dict[str, Any]
    expires_at: datetime


class IdempotencyGuard:
    """In-memory/service idempotency store preventing duplicate side effects (TOOL-004 §15.5)."""

    def __init__(self, ttl_hours: int = 24) -> None:
        self.ttl_hours = ttl_hours
        self._store: dict[tuple[UUID, str, str], _IdempotencyEntry] = {}

    def check_or_record(
        self,
        workspace_id: UUID,
        tool_id: str,
        idempotency_key: str,
        payload: dict[str, Any],
        result_producer: Any,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        ref_now = (now or datetime.now(UTC)).astimezone(UTC)
        key = (workspace_id, tool_id, idempotency_key)
        payload_hash = compute_idempotency_hash(payload)

        existing = self._store.get(key)
        if existing is not None and existing.expires_at > ref_now:
            if existing.payload_hash != payload_hash:
                raise AppError(
                    code="IDEMPOTENCY_CONFLICT",
                    message="Idempotency key was reused with a different payload.",
                    status_code=409,
                )
            return existing.result

        result = result_producer()
        self._store[key] = _IdempotencyEntry(
            payload_hash=payload_hash,
            result=result,
            expires_at=ref_now + timedelta(hours=self.ttl_hours),
        )
        return result


class NotificationRateLimiter:
    """Enforces 5-min cooldown per rule and max 10 external emails/hour/workspace (SEC-008 §7)."""

    def __init__(self, cooldown_seconds: int = 300, max_per_hour: int = 10) -> None:
        self.cooldown_seconds = cooldown_seconds
        self.max_per_hour = max_per_hour
        self._last_sent_by_rule: dict[tuple[UUID, str], datetime] = {}
        self._hourly_history: dict[UUID, list[datetime]] = {}

    def check_and_record(
        self, workspace_id: UUID, rule_key: str, now: datetime | None = None
    ) -> None:
        ref_now = (now or datetime.now(UTC)).astimezone(UTC)

        last_ts = self._last_sent_by_rule.get((workspace_id, rule_key))
        if last_ts is not None and (ref_now - last_ts).total_seconds() < self.cooldown_seconds:
            raise AppError(
                code="NOTIFICATION_COOLDOWN_ACTIVE",
                message=f"Notification cooldown ({self.cooldown_seconds}s) active for '{rule_key}'.",
                status_code=429,
                retryable=True,
            )

        cutoff = ref_now - timedelta(hours=1)
        history = [ts for ts in self._hourly_history.get(workspace_id, []) if ts > cutoff]
        if len(history) >= self.max_per_hour:
            raise AppError(
                code="TOOL_RATE_LIMITED",
                message=f"Workspace exceeded {self.max_per_hour} notifications per hour limit.",
                status_code=429,
                retryable=True,
            )

        history.append(ref_now)
        self._hourly_history[workspace_id] = history
        self._last_sent_by_rule[(workspace_id, rule_key)] = ref_now


idempotency_guard = IdempotencyGuard()
notification_rate_limiter = NotificationRateLimiter()
