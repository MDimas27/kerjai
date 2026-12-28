"""document, document_version, document_link tables (FR-090; INV-01/29)

TODO-DECISION(OD-20): retention_policy/legal_hold columns are seams only.
TODO-DECISION(OD-21): classification is optional metadata only.
FR-090 AC-3: malware_scan_status seam default NOT_SCANNED (no AV engine).

Revision ID: 0008_documents
Revises: 0007_mfa_seam
Create Date: 2026-12-29

"""
from alembic import op
import sqlalchemy as sa

revision = "0008_documents"
down_revision = "0007_mfa_seam"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "document",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("mime_type", sa.String(length=128), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("checksum_sha256", sa.String(length=64), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("classification", sa.String(length=100), nullable=True),
        sa.Column("malware_scan_status", sa.String(length=32), nullable=False),
        sa.Column("retention_policy", sa.String(length=100), nullable=True),
        sa.Column("legal_hold", sa.Boolean(), nullable=False),
        sa.Column("upload_idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("upload_payload_hash", sa.String(length=64), nullable=True),
        sa.Column("uploaded_by", sa.Uuid(), nullable=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("storage_key", name="uq_document_storage_key"),
        sa.UniqueConstraint(
            "workspace_id",
            "company_id",
            "upload_idempotency_key",
            name="uq_document_idempotency",
        ),
    )
    op.create_index("ix_document_workspace_id", "document", ["workspace_id"])
    op.create_index("ix_document_company_id", "document", ["company_id"])
    op.create_index("ix_document_branch_id", "document", ["branch_id"])
    op.create_index("ix_document_status", "document", ["status"])

    op.create_table(
        "document_version",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "document_id",
            sa.Uuid(),
            sa.ForeignKey("document.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("checksum_sha256", sa.String(length=64), nullable=False),
        sa.Column("mime_type", sa.String(length=128), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("storage_key", name="uq_document_version_storage_key"),
        sa.UniqueConstraint("document_id", "version", name="uq_document_version"),
    )
    op.create_index("ix_document_version_document_id", "document_version", ["document_id"])

    op.create_table(
        "document_link",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "document_id",
            sa.Uuid(),
            sa.ForeignKey("document.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "document_id", "entity_type", "entity_id", name="uq_document_link"
        ),
    )
    op.create_index("ix_document_link_document_id", "document_link", ["document_id"])
    op.create_index("ix_document_link_workspace_id", "document_link", ["workspace_id"])
    op.create_index("ix_document_link_company_id", "document_link", ["company_id"])


def downgrade() -> None:
    op.drop_table("document_link")
    op.drop_table("document_version")
    op.drop_table("document")
