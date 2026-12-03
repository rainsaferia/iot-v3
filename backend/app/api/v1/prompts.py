from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.core.exceptions import AppError
from app.core.rbac import Permission
from app.infrastructure.database.models.ai_harness import PromptVersion
from app.infrastructure.database.session import get_db_session

router = APIRouter(prefix="/ai/prompts", tags=["ai-prompts"])


class PromptDraftCreateRequest(BaseModel):
    prompt_id: str = Field(min_length=2, max_length=64)
    agent_id: str | None = Field(default=None, max_length=32)
    version: str = Field(min_length=1, max_length=32)
    content: str = Field(min_length=1)
    change_description: str | None = None


def _serialize_prompt(row: PromptVersion) -> dict:
    return {
        "id": str(row.id),
        "prompt_id": row.prompt_id,
        "agent_id": row.agent_id,
        "version": row.version,
        "content": row.content,
        "status": row.status,
        "change_description": row.change_description,
        "created_by": str(row.created_by) if row.created_by else None,
        "approved_by": str(row.approved_by) if row.approved_by else None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "approved_at": row.approved_at.isoformat() if row.approved_at else None,
    }


@router.get("")
async def list_prompts(
    request: Request,
    agent_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.PROMPT_MANAGE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    stmt = select(PromptVersion).order_by(PromptVersion.created_at.desc())
    if agent_id:
        stmt = stmt.where(PromptVersion.agent_id == agent_id)
    if status:
        stmt = stmt.where(PromptVersion.status == status.upper())
    rows = (await session.execute(stmt)).scalars().all()
    return {
        "data": [_serialize_prompt(r) for r in rows],
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("", status_code=201)
async def create_prompt_draft(
    payload: PromptDraftCreateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.PROMPT_MANAGE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    existing = (
        await session.execute(
            select(PromptVersion).where(
                PromptVersion.prompt_id == payload.prompt_id,
                PromptVersion.version == payload.version,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise AppError(
            code="CONFLICT",
            message=f"Prompt '{payload.prompt_id}' version '{payload.version}' already exists.",
            status_code=409,
        )

    draft = PromptVersion(
        prompt_id=payload.prompt_id,
        agent_id=payload.agent_id,
        version=payload.version,
        content=payload.content,
        status="DRAFT",
        change_description=payload.change_description,
        created_by=ctx.user.id,
    )
    session.add(draft)
    await session.commit()
    await session.refresh(draft)
    return {
        "data": _serialize_prompt(draft),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/{prompt_id}/activate")
async def activate_prompt_version(
    prompt_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.PROMPT_MANAGE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    target = (
        await session.execute(select(PromptVersion).where(PromptVersion.id == prompt_id))
    ).scalar_one_or_none()
    if target is None:
        raise AppError(
            code="RESOURCE_NOT_FOUND",
            message="Prompt version not found.",
            status_code=404,
        )

    await session.execute(
        update(PromptVersion)
        .where(
            PromptVersion.prompt_id == target.prompt_id,
            PromptVersion.status == "ACTIVE",
            PromptVersion.id != target.id,
        )
        .values(status="ARCHIVED")
    )
    target.status = "ACTIVE"
    target.approved_by = ctx.user.id
    target.approved_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(target)
    return {
        "data": _serialize_prompt(target),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }
