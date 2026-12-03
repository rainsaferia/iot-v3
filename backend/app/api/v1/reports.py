from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.core.rbac import Permission
from app.infrastructure.database.session import get_db_session
from app.modules.reporting.schemas import ReportExportRequest
from app.modules.reporting.service import ReportingService

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("")
async def list_reports(
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.REPORT_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    items = await ReportingService(session).list_reports(ctx.workspace_id)
    return {
        "data": [i.model_dump(mode="json") for i in items],
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/{report_id}/export")
async def export_report(
    report_id: UUID,
    payload: ReportExportRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.REPORT_EXPORT)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    exp = await ReportingService(session).export_report(
        ctx.workspace_id, ctx.user.id, report_id, payload
    )
    return {
        "data": exp.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.get("/exports/{export_id}/download")
async def download_report_export(
    export_id: UUID,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.REPORT_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> Response:
    content, mime, filename = await ReportingService(session).get_export_file(
        ctx.workspace_id, export_id
    )
    return Response(
        content=content,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
