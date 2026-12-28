"""Workspace, Company, Branch models (FR-001; ARD §6.2-§6.3).

Structure supports multi-company/branch expansion but R0 displays a single
company (OD-04 OPEN, TODO-DECISION(OD-04)).
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models_base import TimestampMixin, UUIDPrimaryKeyMixin

STATUS_ACTIVE = "ACTIVE"
STATUS_INACTIVE = "INACTIVE"


class Workspace(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "workspace"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    # FR-001 AC-1: unique id + active/inactive status
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)


class Company(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "company"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspace.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # FR-001 AC-2: legal name, display name, base currency, timezone, optional address
    legal_name: Mapped[str] = mapped_column(String(200), nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    base_currency: Mapped[str] = mapped_column(String(3), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)


class Branch(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "branch"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspace.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("company.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)
