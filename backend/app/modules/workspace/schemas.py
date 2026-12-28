"""Workspace module schemas (FR-001)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.shared.money import MoneyError, validate_currency


def _validate_timezone(value: str) -> str:
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("timezone tidak valid") from exc
    return value


class WorkspaceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    status: str
    created_at: datetime
    updated_at: datetime


class WorkspaceUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class ReasonRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class CompanyBase(BaseModel):
    legal_name: str = Field(min_length=1, max_length=200)
    display_name: str = Field(min_length=1, max_length=200)
    base_currency: str
    timezone: str
    address: str | None = None

    @field_validator("base_currency")
    @classmethod
    def _currency(cls, v: str) -> str:
        try:
            return validate_currency(v)
        except MoneyError as exc:
            raise ValueError(str(exc)) from exc

    @field_validator("timezone")
    @classmethod
    def _tz(cls, v: str) -> str:
        return _validate_timezone(v)


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(BaseModel):
    legal_name: str | None = Field(default=None, min_length=1, max_length=200)
    display_name: str | None = Field(default=None, min_length=1, max_length=200)
    base_currency: str | None = None
    timezone: str | None = None
    address: str | None = None

    @field_validator("base_currency")
    @classmethod
    def _currency(cls, v: str | None) -> str | None:
        if v is None:
            return None
        try:
            return validate_currency(v)
        except MoneyError as exc:
            raise ValueError(str(exc)) from exc

    @field_validator("timezone")
    @classmethod
    def _tz(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _validate_timezone(v)


class CompanyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    legal_name: str
    display_name: str
    base_currency: str
    timezone: str
    address: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class BranchCreate(BaseModel):
    company_id: UUID
    name: str = Field(min_length=1, max_length=200)


class BranchUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class BranchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    company_id: UUID
    name: str
    status: str
    created_at: datetime
    updated_at: datetime
