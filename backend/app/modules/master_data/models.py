"""Master data models (FR-004; INV-01, INV-07; ARD §6.2-6.3).

TODO-DECISION(OD-02): no costing/valuation fields on Item.
TODO-DECISION(OD-03): TaxCode is reference data only (no rate, no tax engine).
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models_base import TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin

STATUS_ACTIVE = "ACTIVE"
STATUS_INACTIVE = "INACTIVE"


class Uom(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "uom"
    __table_args__ = (UniqueConstraint("workspace_id", "company_id", "code", name="uq_uom_code"),)

    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)


class UomConversion(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "uom_conversion"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "company_id", "from_uom_id", "to_uom_id", name="uq_uom_conversion"
        ),
    )

    from_uom_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("uom.id", ondelete="RESTRICT"), nullable=False
    )
    to_uom_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("uom.id", ondelete="RESTRICT"), nullable=False
    )
    # INV-02: defined precision for quantity conversion.
    factor: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)


class Currency(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "currency"
    __table_args__ = (
        UniqueConstraint("workspace_id", "company_id", "code", name="uq_currency_code"),
    )

    code: Mapped[str] = mapped_column(String(3), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)


class Warehouse(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "warehouse"
    __table_args__ = (
        UniqueConstraint("workspace_id", "company_id", "code", name="uq_warehouse_code"),
    )

    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)


class Item(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "item"
    __table_args__ = (UniqueConstraint("workspace_id", "company_id", "code", name="uq_item_code"),)

    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    base_uom_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("uom.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)
    # TODO-DECISION(OD-02): no costing method / valuation fields here.


class Customer(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "customer"
    __table_args__ = (
        UniqueConstraint("workspace_id", "company_id", "code", name="uq_customer_code"),
    )

    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)


class Supplier(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "supplier"
    __table_args__ = (
        UniqueConstraint("workspace_id", "company_id", "code", name="uq_supplier_code"),
    )

    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)


class TaxCode(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "tax_code"
    __table_args__ = (
        UniqueConstraint("workspace_id", "company_id", "code", name="uq_tax_code_code"),
    )

    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=STATUS_ACTIVE)
    # TODO-DECISION(OD-03): no tax rate / calculation rule here.
