from typing import Generic, TypeVar
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared SQLAlchemy 2.x Declarative Base for all ZORIVA domains."""


ModelT = TypeVar("ModelT", bound=Base)


class WorkspaceScopedRepository(Generic[ModelT]):
    """Base repository enforcing mandatory workspace_id scoping (DATA-006 §6)."""

    model: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, workspace_id: UUID, record_id: UUID) -> ModelT | None:
        stmt = select(self.model).where(
            self.model.workspace_id == workspace_id,  # type: ignore[attr-defined]
            self.model.id == record_id,  # type: ignore[attr-defined]
        )
        if hasattr(self.model, "deleted_at"):
            stmt = stmt.where(self.model.deleted_at.is_(None))  # type: ignore[attr-defined]
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_workspace(
        self, workspace_id: UUID, limit: int = 100, offset: int = 0
    ) -> list[ModelT]:
        stmt = (
            select(self.model)
            .where(self.model.workspace_id == workspace_id)  # type: ignore[attr-defined]
            .limit(limit)
            .offset(offset)
        )
        if hasattr(self.model, "deleted_at"):
            stmt = stmt.where(self.model.deleted_at.is_(None))  # type: ignore[attr-defined]
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
