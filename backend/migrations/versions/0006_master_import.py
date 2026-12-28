"""master_import_batch table (FR-004 AC-4/AC-5; INV-06)

Revision ID: 0006_master_import
Revises: 0005_master_data
Create Date: 2026-12-28

"""
from alembic import op
import sqlalchemy as sa

revision = "0006_master_import"
down_revision = "0005_master_data"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "master_import_batch",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=True),
        sa.Column("resource", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=True),
        sa.Column("rows", sa.JSON(), nullable=False),
        sa.Column("errors", sa.JSON(), nullable=False),
        sa.Column("duplicate_candidates", sa.JSON(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("payload_hash", sa.String(length=64), nullable=True),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("committed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "workspace_id", "company_id", "idempotency_key", name="uq_import_idempotency"
        ),
    )
    op.create_index("ix_master_import_batch_workspace_id", "master_import_batch", ["workspace_id"])
    op.create_index("ix_master_import_batch_company_id", "master_import_batch", ["company_id"])
    op.create_index("ix_master_import_batch_branch_id", "master_import_batch", ["branch_id"])


def downgrade() -> None:
    op.drop_table("master_import_batch")
