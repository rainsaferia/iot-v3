from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AppError
from app.core.rbac import get_effective_permissions
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.infrastructure.database.models.identity import (
    User,
    UserSession,
    Workspace,
    WorkspaceMember,
)
from app.modules.auth.schemas import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserProfileResponse,
    WorkspaceMembershipOut,
)


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def register(self, payload: RegisterRequest) -> User:
        existing = await self.session.execute(
            select(User).where(User.email == payload.email.lower())
        )
        if existing.scalar_one_or_none() is not None:
            raise AppError(
                code="EMAIL_ALREADY_REGISTERED",
                message="An account with this email already exists.",
                status_code=409,
            )

        user = User(
            email=payload.email.lower(),
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            timezone=payload.timezone,
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def login(
        self, payload: LoginRequest, user_agent: str | None = None, ip_address: str | None = None
    ) -> TokenResponse:
        res = await self.session.execute(select(User).where(User.email == payload.email.lower()))
        user = res.scalar_one_or_none()
        if user is None or not verify_password(payload.password, user.password_hash):
            raise AppError(
                code="INVALID_CREDENTIALS",
                message="Invalid email or password.",
                status_code=401,
            )
        if not user.is_active:
            raise AppError(
                code="ACCOUNT_INACTIVE",
                message="User account is inactive.",
                status_code=403,
            )

        now = datetime.now(timezone.utc)
        user.last_login_at = now
        raw_refresh, refresh_hash = generate_refresh_token()
        db_session = UserSession(
            user_id=user.id,
            refresh_token_hash=refresh_hash,
            user_agent=user_agent,
            ip_address=ip_address,
            expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        )
        self.session.add(db_session)
        await self.session.commit()

        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=raw_refresh,
            expires_in_seconds=settings.access_token_expire_minutes * 60,
        )

    async def refresh(
        self, raw_refresh_token: str, user_agent: str | None = None, ip_address: str | None = None
    ) -> TokenResponse:
        token_hash = hash_refresh_token(raw_refresh_token)
        res = await self.session.execute(
            select(UserSession).where(UserSession.refresh_token_hash == token_hash)
        )
        existing_session = res.scalar_one_or_none()
        if existing_session is None:
            raise AppError(
                code="AUTH_TOKEN_INVALID",
                message="Invalid refresh token.",
                status_code=401,
            )

        now = datetime.now(timezone.utc)
        # Reuse detection (SEC-008 §2.1): if already revoked, revoke all user sessions
        if existing_session.revoked_at is not None:
            await self.session.execute(
                update(UserSession)
                .where(UserSession.user_id == existing_session.user_id)
                .values(revoked_at=now)
            )
            await self.session.commit()
            raise AppError(
                code="REFRESH_TOKEN_REUSED",
                message="Refresh token reuse detected. All sessions revoked.",
                status_code=401,
            )

        if existing_session.expires_at <= now:
            raise AppError(
                code="AUTH_TOKEN_EXPIRED",
                message="Refresh token has expired.",
                status_code=401,
            )

        existing_session.revoked_at = now
        new_raw, new_hash = generate_refresh_token()
        new_session = UserSession(
            user_id=existing_session.user_id,
            refresh_token_hash=new_hash,
            user_agent=user_agent,
            ip_address=ip_address,
            expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        )
        self.session.add(new_session)
        await self.session.commit()

        return TokenResponse(
            access_token=create_access_token(existing_session.user_id),
            refresh_token=new_raw,
            expires_in_seconds=settings.access_token_expire_minutes * 60,
        )

    async def logout(self, raw_refresh_token: str) -> None:
        token_hash = hash_refresh_token(raw_refresh_token)
        now = datetime.now(timezone.utc)
        await self.session.execute(
            update(UserSession)
            .where(UserSession.refresh_token_hash == token_hash, UserSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await self.session.commit()

    async def get_profile(self, user: User) -> UserProfileResponse:
        rows = await self.session.execute(
            select(WorkspaceMember, Workspace)
            .join(Workspace, Workspace.id == WorkspaceMember.workspace_id)
            .where(WorkspaceMember.user_id == user.id)
        )
        memberships = [
            WorkspaceMembershipOut(
                workspace_id=ws.id,
                workspace_name=ws.name,
                workspace_slug=ws.slug,
                role=wm.role,
                permissions=sorted(get_effective_permissions(wm.role, wm.custom_permissions)),
            )
            for wm, ws in rows.all()
        ]
        return UserProfileResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            timezone=user.timezone,
            is_active=user.is_active,
            last_login_at=user.last_login_at,
            workspaces=memberships,
        )
