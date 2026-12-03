from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.rbac import get_effective_permissions, has_permissions
from app.core.security import decode_access_token
from app.infrastructure.database.models.identity import User, WorkspaceMember
from app.infrastructure.database.session import get_db_session

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedWorkspaceContext:
    user: User
    workspace_id: UUID
    role: str
    permissions: frozenset[str]


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            code="AUTH_TOKEN_MISSING",
            message="Authorization bearer token is required.",
            status_code=401,
        )

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = UUID(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise AppError(
            code="AUTH_TOKEN_INVALID",
            message="Invalid token subject.",
            status_code=401,
        ) from exc

    res = await session.execute(select(User).where(User.id == user_id))
    user = res.scalar_one_or_none()
    if user is None or not user.is_active:
        raise AppError(
            code="AUTH_USER_INVALID",
            message="User account not found or inactive.",
            status_code=401,
        )
    return user


async def get_workspace_context(
    x_workspace_id: str | None = Header(default=None, alias="X-Workspace-Id"),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> AuthenticatedWorkspaceContext:
    if not x_workspace_id:
        raise AppError(
            code="WORKSPACE_HEADER_MISSING",
            message="X-Workspace-Id header is required.",
            status_code=400,
        )
    try:
        workspace_id = UUID(x_workspace_id)
    except ValueError as exc:
        raise AppError(
            code="INVALID_WORKSPACE_ID",
            message="X-Workspace-Id must be a valid UUID.",
            status_code=400,
        ) from exc

    res = await session.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
        )
    )
    membership = res.scalar_one_or_none()
    if membership is None:
        raise AppError(
            code="WORKSPACE_ACCESS_DENIED",
            message="You do not have access to this workspace.",
            status_code=403,
        )

    perms = get_effective_permissions(membership.role, membership.custom_permissions)
    return AuthenticatedWorkspaceContext(
        user=user,
        workspace_id=workspace_id,
        role=membership.role,
        permissions=perms,
    )


def require_permissions(*required: str):
    async def _checker(
        ctx: AuthenticatedWorkspaceContext = Depends(get_workspace_context),
    ) -> AuthenticatedWorkspaceContext:
        if not has_permissions(ctx.role, required, ctx.permissions):
            raise AppError(
                code="PERMISSION_DENIED",
                message="You do not have the required permission for this action.",
                status_code=403,
                details={"required": list(required)},
            )
        return ctx

    return _checker
