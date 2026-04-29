"""add document chunk char count and ordering index

Revision ID: 20260427_0003
Revises: 20260427_0002
Create Date: 2026-04-27 15:50:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "20260427_0003"
down_revision: str | None = "20260427_0002"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "document_chunks",
        sa.Column(
            "char_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.alter_column("document_chunks", "char_count", server_default=None)
    op.create_index(
        "ix_document_chunks_source_id_chunk_index",
        "document_chunks",
        ["source_id", "chunk_index"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_document_chunks_source_id_chunk_index", table_name="document_chunks")
    op.drop_column("document_chunks", "char_count")

