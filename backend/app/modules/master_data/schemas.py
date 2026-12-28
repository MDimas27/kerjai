"""Master data schemas (FR-004)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.shared.money import MoneyError, validate_currency


class _ReadBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    company_id: UUID
    code: str
    name: str
    status: str
    created_at: datetime
    updated_at: datetime


class CodeNameCreate(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)


class CodeNameUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=64)
    name: str | None = Field(default=None, min_length=1, max_length=200)


class UomRead(_ReadBase):
    pass


class CurrencyCreate(CodeNameCreate):
    @field_validator("code")
    @classmethod
    def _currency(cls, v: str) -> str:
        try:
            return validate_currency(v.strip().upper())
        except MoneyError as exc:
            raise ValueError(str(exc)) from exc


class CurrencyUpdate(BaseModel):
    code: str | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)

    @field_validator("code")
    @classmethod
    def _currency(cls, v: str | None) -> str | None:
        if v is None:
            return None
        try:
            return validate_currency(v.strip().upper())
        except MoneyError as exc:
            raise ValueError(str(exc)) from exc


class CurrencyRead(_ReadBase):
    pass


class WarehouseCreate(CodeNameCreate):
    address: str | None = None


class WarehouseUpdate(CodeNameUpdate):
    address: str | None = None


class WarehouseRead(_ReadBase):
    address: str | None = None


class ItemCreate(CodeNameCreate):
    description: str | None = None
    base_uom_id: UUID


class ItemUpdate(CodeNameUpdate):
    description: str | None = None
    base_uom_id: UUID | None = None


class ItemRead(_ReadBase):
    description: str | None = None
    base_uom_id: UUID


class PartyCreate(CodeNameCreate):
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=64)
    address: str | None = None


class PartyUpdate(CodeNameUpdate):
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=64)
    address: str | None = None


class CustomerRead(_ReadBase):
    email: str | None = None
    phone: str | None = None
    address: str | None = None


class SupplierRead(_ReadBase):
    email: str | None = None
    phone: str | None = None
    address: str | None = None


class TaxCodeRead(_ReadBase):
    pass


class UomConversionCreate(BaseModel):
    from_uom_id: UUID
    to_uom_id: UUID
    factor: Decimal = Field(gt=0)


class UomConversionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    company_id: UUID
    from_uom_id: UUID
    to_uom_id: UUID
    factor: Decimal
    status: str
    created_at: datetime
    updated_at: datetime


class ReasonRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)
