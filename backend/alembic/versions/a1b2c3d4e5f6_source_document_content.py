"""Add accession_number and markdown content to source_documents.

Revision ID: a1b2c3d4e5f6
Revises: d2dc1c21c3b4
Create Date: 2026-07-06 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "a1b2c3d4e5f6"
down_revision = "d2dc1c21c3b4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "source_documents",
        sa.Column("accession_number", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "source_documents",
        sa.Column("content", sa.Text(), nullable=True),
    )
    op.create_unique_constraint(
        "uq_source_documents_accession_number",
        "source_documents",
        ["accession_number"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_source_documents_accession_number",
        "source_documents",
        type_="unique",
    )
    op.drop_column("source_documents", "content")
    op.drop_column("source_documents", "accession_number")
