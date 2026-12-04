from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    AuthenticatedWorkspaceContext,
    get_current_user,
    get_workspace_context,
)
from app.core.rate_limit import AUTH_LOGIN_LIMIT, rate_limiter
from app.core.ws_tickets import ws_ticket_store
from app.infrastructure.database.models.identity import User
from app.infrastructure.database.session import get_db_session
from app.modules.auth.schemas import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserProfileResponse,
)
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = AuthService(session)
    user = await service.register(payload)
    return {
        "data": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
        },
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    client_ip = request.client.host if request.client else "unknown"
    rate_limiter.check("auth_login", client_ip, *AUTH_LOGIN_LIMIT)
    service = AuthService(session)
    tokens: TokenResponse = await service.login(
        payload,
        user_agent=request.headers.get("User-Agent"),
        ip_address=request.client.host if request.client else None,
    )
    return {
        "data": tokens.model_dump(),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.post("/refresh")
async def refresh(
    payload: RefreshRequest,
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = AuthService(session)
    tokens = await service.refresh(
        payload.refresh_token,
        user_agent=request.headers.get("User-Agent"),
        ip_address=request.client.host if request.client else None,
    )
    return {
        "data": tokens.model_dump(),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.post("/logout")
async def logout(
    payload: LogoutRequest,
    request: Request,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = AuthService(session)
    await service.logout(payload.refresh_token)
    return {
        "data": {"logged_out": True},
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.get("/me")
async def get_me(
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = AuthService(session)
    profile: UserProfileResponse = await service.get_profile(user)
    return {
        "data": profile.model_dump(mode="json"),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.post("/ws-ticket")
async def issue_ws_ticket(
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(get_workspace_context),
) -> dict:
    ticket = ws_ticket_store.issue(ctx.user.id, ctx.workspace_id)
    return {
        "data": {
            "ticket": ticket,
            "expires_in_seconds": ws_ticket_store.ttl_seconds,
        },
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }
