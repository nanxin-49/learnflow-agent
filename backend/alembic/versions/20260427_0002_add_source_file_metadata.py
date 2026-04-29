"""add source file metadata columns

Revision ID: 20260427_0002
Revises: 20260426_0001
Create Date: 2026-04-27 10:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "20260427_0002"
down_revision: str | None = "20260426_0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("sources", sa.Column("content_type", sa.String(length=255), nullable=True))
    op.add_column(
        "sources",
        sa.Column(
            "size_bytes",
            sa.BigInteger(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.alter_column("sources", "size_bytes", server_default=None)


def downgrade() -> None:
    op.drop_column("sources", "size_bytes")
    op.drop_column("sources", "content_type")

