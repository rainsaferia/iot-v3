from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.encryption import encrypt_secret
from app.core.exceptions import AppError
from app.infrastructure.database.models.iot import DataSource
from app.modules.data_sources.schemas import DataSourceCreateRequest, DataSourceOut


def _to_out(ds: DataSource) -> DataSourceOut:
    return DataSourceOut(
        id=ds.id,
        workspace_id=ds.workspace_id,
        source_code=ds.source_code,
        name=ds.name,
        source_type=ds.source_type,
        status=ds.status,
        config=ds.config,
        has_secrets=ds.encrypted_secrets is not None,
        last_ingested_at=ds.last_ingested_at,
        created_at=ds.created_at,
        updated_at=ds.updated_at,
    )


class DataSourceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_data_sources(
        self,
        workspace_id: UUID,
        source_type: str | None = None,
        active_only: bool = False,
    ) -> list[DataSourceOut]:
        filters = [DataSource.workspace_id == workspace_id, DataSource.deleted_at.is_(None)]
        if source_type:
            filters.append(DataSource.source_type == source_type)
        if active_only:
            filters.append(DataSource.status == "ACTIVE")

        stmt = select(DataSource).where(*filters).order_by(DataSource.created_at.desc())
        rows = (await self.session.execute(stmt)).scalars().all()
        return [_to_out(row) for row in rows]

    async def create_data_source(
        self, workspace_id: UUID, payload: DataSourceCreateRequest
    ) -> DataSourceOut:
        existing = await self.session.execute(
            select(DataSource).where(
                DataSource.workspace_id == workspace_id,
                DataSource.source_code == payload.source_code,
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise AppError(
                code="DATASOURCE_CODE_EXISTS",
                message=f"Data source code '{payload.source_code}' already exists in workspace.",
                status_code=409,
            )

        encrypted = encrypt_secret(payload.secrets) if payload.secrets else None
        ds = DataSource(
            workspace_id=workspace_id,
            source_code=payload.source_code,
            name=payload.name,
            source_type=payload.source_type,
            config=payload.config,
            encrypted_secrets=encrypted,
        )
        self.session.add(ds)
        await self.session.commit()
        await self.session.refresh(ds)
        return _to_out(ds)
