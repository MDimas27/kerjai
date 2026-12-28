"""Document storage models (FR-090; INV-01; ARD §9.1).

TODO-DECISION(OD-20): retention_policy/legal_hold are seams only; no purge job.
TODO-DECISION(OD-21): classification is optional metadata only (no routing).
FR-090 AC-3: malware_scan_status seam (NOT_SCANNED) - no AV engine.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models_base import TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin, utcnow

STATUS_ACTIVE = "ACTIVE"
STATUS_INACTIVE = "INACTIVE"
MALWARE_NOT_SCANNED = "NOT_SCANNED"


class Document(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "document"
    __table_args__ = (
        UniqueConstraint("storage_key", name="uq_document_storage_key"),
        UniqueConstraint(
            "workspace_id",
            "company_id",
            "upload_idempotency_key",
            name="uq_document_idempotency",
        ),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)
    # TODO-DECISION(OD-21): classification is metadata only.
    classification: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # FR-090 AC-3: malware scanning seam.
    malware_scan_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=MALWARE_NOT_SCANNED
    )
    # TODO-DECISION(OD-20): retention/legal hold seams.
    retention_policy: Mapped[str | None] = mapped_column(String(100), nullable=True)
    legal_hold: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    upload_idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    upload_payload_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="api")


class DocumentVersion(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "document_version"
    __table_args__ = (
        UniqueConstraint("storage_key", name="uq_document_version_storage_key"),
        UniqueConstraint("document_id", "version", name="uq_document_version"),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("document.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class DocumentLink(UUIDPrimaryKeyMixin, Base):
    """Seam for R1 transaction attachments (FR-090 AC-4)."""

    __tablename__ = "document_link"
    __table_args__ = (
        UniqueConstraint("document_id", "entity_type", "entity_id", name="uq_document_link"),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("document.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
