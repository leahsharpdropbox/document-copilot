"""Add retrieval metadata columns to document_chunks.

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-07-08 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "b2c3d4e5f6a7"
down_revision = "a1b2c3d4e5f6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("document_chunks", sa.Column("page", sa.Integer(), nullable=True))
    op.add_column(
        "document_chunks",
        sa.Column("section", sa.String(length=512), nullable=True),
    )
    op.add_column(
        "document_chunks",
        sa.Column("ticker", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "document_chunks",
        sa.Column("filing_type", sa.String(length=128), nullable=True),
    )
    op.add_column(
        "document_chunks",
        sa.Column("fiscal_year", sa.String(length=32), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("document_chunks", "fiscal_year")
    op.drop_column("document_chunks", "filing_type")
    op.drop_column("document_chunks", "ticker")
    op.drop_column("document_chunks", "section")
    op.drop_column("document_chunks", "page")
