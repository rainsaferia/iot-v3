from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.rbac import WorkspaceRole
from app.infrastructure.database.models.identity import User, Workspace, WorkspaceMember
from app.modules.workspaces.schemas import (
    WorkspaceCreateRequest,
    WorkspaceMemberAddRequest,
    WorkspaceMemberOut,
    WorkspaceOut,
)


class WorkspaceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_user(self, user_id: UUID) -> list[WorkspaceOut]:
        rows = await self.session.execute(
            select(Workspace, WorkspaceMember.role)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(WorkspaceMember.user_id == user_id)
            .order_by(Workspace.created_at.desc())
        )
        return [
            WorkspaceOut(
                id=ws.id,
                name=ws.name,
                slug=ws.slug,
                timezone=ws.timezone,
                role=role,
                created_at=ws.created_at,
            )
            for ws, role in rows.all()
        ]

    async def create_workspace(
        self, creator_id: UUID, payload: WorkspaceCreateRequest
    ) -> WorkspaceOut:
        existing = await self.session.execute(
            select(Workspace).where(Workspace.slug == payload.slug)
        )
        if existing.scalar_one_or_none() is not None:
            raise AppError(
                code="WORKSPACE_SLUG_EXISTS",
                message=f"Workspace slug '{payload.slug}' is already taken.",
                status_code=409,
            )

        ws = Workspace(
            name=payload.name,
            slug=payload.slug,
            timezone=payload.timezone,
            created_by=creator_id,
        )
        self.session.add(ws)
        await self.session.flush()

        member = WorkspaceMember(
            workspace_id=ws.id,
            user_id=creator_id,
            role=WorkspaceRole.OWNER.value,
        )
        self.session.add(member)
        await self.session.commit()
        await self.session.refresh(ws)

        return WorkspaceOut(
            id=ws.id,
            name=ws.name,
            slug=ws.slug,
            timezone=ws.timezone,
            role=WorkspaceRole.OWNER.value,
            created_at=ws.created_at,
        )

    async def list_members(self, workspace_id: UUID) -> list[WorkspaceMemberOut]:
        rows = await self.session.execute(
            select(WorkspaceMember, User)
            .join(User, User.id == WorkspaceMember.user_id)
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(WorkspaceMember.created_at.asc())
        )
        return [
            WorkspaceMemberOut(
                user_id=u.id,
                email=u.email,
                full_name=u.full_name,
                role=wm.role,
                created_at=wm.created_at,
            )
            for wm, u in rows.all()
        ]

    async def add_member(
        self, workspace_id: UUID, payload: WorkspaceMemberAddRequest
    ) -> WorkspaceMemberOut:
        user_res = await self.session.execute(select(User).where(User.id == payload.user_id))
        user = user_res.scalar_one_or_none()
        if user is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="User not found.", status_code=404)

        existing = await self.session.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == payload.user_id,
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise AppError(
                code="MEMBER_ALREADY_EXISTS",
                message="User is already a member of this workspace.",
                status_code=409,
            )

        member = WorkspaceMember(
            workspace_id=workspace_id,
            user_id=payload.user_id,
            role=payload.role.value,
        )
        self.session.add(member)
        await self.session.commit()
        await self.session.refresh(member)
        return WorkspaceMemberOut(
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=member.role,
            created_at=member.created_at,
        )
