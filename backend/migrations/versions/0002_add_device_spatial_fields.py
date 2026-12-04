"""Add optional site_zone and geo_coords columns to devices table.

Revision ID: 0002_add_device_spatial_fields
Revises: 0001_initial_schema
Create Date: 2026-12-04
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_add_device_spatial_fields"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("devices", sa.Column("site_zone", sa.String(length=120), nullable=True))
    op.add_column(
        "devices",
        sa.Column("geo_coords", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_index("ix_devices_ws_site_zone", "devices", ["workspace_id", "site_zone"])


def downgrade() -> None:
    op.drop_index("ix_devices_ws_site_zone", table_name="devices")
    op.drop_column("devices", "geo_coords")
    op.drop_column("devices", "site_zone")
