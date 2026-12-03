from uuid import uuid4

import pytest

from app.core.exceptions import AppError
from app.core.rbac import Permission, WorkspaceRole, has_permissions
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)


def test_argon2_password_hashing_and_verification():
    hashed = hash_password("ZorivaStrongPass!2026")
    assert hashed != "ZorivaStrongPass!2026"
    assert verify_password("ZorivaStrongPass!2026", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_access_token_roundtrip_and_invalid_token():
    uid = uuid4()
    token = create_access_token(uid)
    payload = decode_access_token(token)
    assert payload["sub"] == str(uid)
    assert payload["type"] == "access"

    with pytest.raises(AppError) as exc_info:
        decode_access_token("not-a-valid-jwt")
    assert exc_info.value.code == "AUTH_TOKEN_INVALID"
    assert exc_info.value.status_code == 401


def test_refresh_token_generation_and_hashing():
    raw, hashed = generate_refresh_token()
    assert len(raw) >= 40
    assert hashed == hash_refresh_token(raw)


def test_rbac_matrix_enforces_role_boundaries():
    # VIEWER: read/analyze allowed, write/activate denied
    assert has_permissions(WorkspaceRole.VIEWER, [Permission.TELEMETRY_READ, Permission.AI_CHAT])
    assert not has_permissions(WorkspaceRole.VIEWER, [Permission.DASHBOARD_WRITE])
    assert not has_permissions(WorkspaceRole.VIEWER, [Permission.WORKFLOW_ACTIVATE])

    # EDITOR: dashboard & workflow draft allowed, activate & prompt manage denied
    assert has_permissions(
        WorkspaceRole.EDITOR,
        [Permission.DASHBOARD_WRITE, Permission.WORKFLOW_CREATE, Permission.REPORT_EXPORT],
    )
    assert not has_permissions(WorkspaceRole.EDITOR, [Permission.WORKFLOW_ACTIVATE])
    assert not has_permissions(WorkspaceRole.EDITOR, [Permission.PROMPT_MANAGE])
    assert not has_permissions(WorkspaceRole.EDITOR, [Permission.NOTIFICATION_SEND])

    # ADMIN & OWNER: full workspace permissions
    for role in (WorkspaceRole.ADMIN, WorkspaceRole.OWNER):
        assert has_permissions(
            role,
            [
                Permission.WORKFLOW_ACTIVATE,
                Permission.NOTIFICATION_SEND,
                Permission.PROMPT_MANAGE,
                Permission.AI_AUDIT_READ,
            ],
        )
