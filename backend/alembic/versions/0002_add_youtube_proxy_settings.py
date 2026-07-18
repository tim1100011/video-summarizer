"""add youtube proxy settings

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-19
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "app_settings",
        sa.Column("youtube_proxy_type", sa.String(20), nullable=False, server_default="none"),
    )
    op.add_column("app_settings", sa.Column("youtube_proxy_url", sa.String(500), nullable=True))
    op.add_column("app_settings", sa.Column("webshare_proxy_username", sa.String(300), nullable=True))
    op.add_column("app_settings", sa.Column("webshare_proxy_password", sa.String(300), nullable=True))


def downgrade() -> None:
    op.drop_column("app_settings", "webshare_proxy_password")
    op.drop_column("app_settings", "webshare_proxy_username")
    op.drop_column("app_settings", "youtube_proxy_url")
    op.drop_column("app_settings", "youtube_proxy_type")
