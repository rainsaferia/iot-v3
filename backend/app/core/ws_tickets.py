import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID


@dataclass(frozen=True)
class WSTicket:
    user_id: UUID
    workspace_id: UUID
    expires_at: datetime


class WSTicketStore:
    """In-memory single-use short-lived WebSocket ticket store (API-007 §4.2)."""

    def __init__(self, ttl_seconds: int = 30) -> None:
        self.ttl_seconds = ttl_seconds
        self._tickets: dict[str, WSTicket] = {}

    def issue(self, user_id: UUID, workspace_id: UUID, now: datetime | None = None) -> str:
        ref_now = (now or datetime.now(UTC)).astimezone(UTC)
        self._prune_expired(ref_now)
        token = secrets.token_urlsafe(32)
        self._tickets[token] = WSTicket(
            user_id=user_id,
            workspace_id=workspace_id,
            expires_at=ref_now + timedelta(seconds=self.ttl_seconds),
        )
        return token

    def consume(
        self, ticket: str, expected_workspace_id: UUID, now: datetime | None = None
    ) -> WSTicket | None:
        ref_now = (now or datetime.now(UTC)).astimezone(UTC)
        entry = self._tickets.pop(ticket, None)
        if entry is None:
            return None
        if entry.expires_at <= ref_now:
            return None
        if entry.workspace_id != expected_workspace_id:
            return None
        return entry

    def _prune_expired(self, ref_now: datetime) -> None:
        expired_keys = [k for k, v in self._tickets.items() if v.expires_at <= ref_now]
        for k in expired_keys:
            self._tickets.pop(k, None)


ws_ticket_store = WSTicketStore(ttl_seconds=30)
