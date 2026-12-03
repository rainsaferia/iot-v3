from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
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
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    }


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> dict:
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
            "timestamp": datetime.now(timezone.utc).isoformat(),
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
            "timestamp": datetime.now(timezone.utc).isoformat(),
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
            "timestamp": datetime.now(timezone.utc).isoformat(),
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
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    }
