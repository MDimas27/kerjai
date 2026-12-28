"""backup_run table (FR-102; PRD §8 BackupRun)

OQ1 decided Opsi (a) - ADR-014: AES-256-GCM + key file outside backup_root (S-6).
TODO-DECISION(OD-08): no RPO/RTO targets or drill schedule numbers here.
TODO-DECISION(OD-20): no retention purge/offsite; backups are local config root.
TODO-DECISION(OQ5): deployment-level rows (workspace/company nullable).

Revision ID: 0009_backup_run
Revises: 0008_documents
Create Date: 2026-12-29

"""
from alembic import op
import sqlalchemy as sa

revision = "0009_backup_run"
down_revision = "0008_documents"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "backup_run",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("checksum_sha256", sa.String(length=64), nullable=True),
        sa.Column("encryption_status", sa.String(length=16), nullable=False),
        sa.Column("encryption_algorithm", sa.String(length=64), nullable=True),
        sa.Column("storage_location", sa.String(length=512), nullable=True),
        sa.Column("verification_status", sa.String(length=16), nullable=False),
        sa.Column("verification_detail", sa.Text(), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("result_summary", sa.JSON(), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("workspace_id", sa.Uuid(), nullable=True),
        sa.Column("company_id", sa.Uuid(), nullable=True),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("idempotency_key", name="uq_backup_run_idempotency"),
    )
    op.create_index("ix_backup_run_kind", "backup_run", ["kind"])
    op.create_index("ix_backup_run_status", "backup_run", ["status"])
    op.create_index("ix_backup_run_started_at", "backup_run", ["started_at"])
    op.create_index("ix_backup_run_workspace_id", "backup_run", ["workspace_id"])
    op.create_index("ix_backup_run_company_id", "backup_run", ["company_id"])


def downgrade() -> None:
    op.drop_table("backup_run")
