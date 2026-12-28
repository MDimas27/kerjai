"""Identity/auth schemas (FR-002, FR-003)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.modules.workspace.schemas import CompanyBase


class BootstrapRequest(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=200)
    workspace_name: str = Field(min_length=1, max_length=200)
    company: CompanyBase


class BootstrapResponse(BaseModel):
    workspace_id: UUID
    company_id: UUID
    user_id: UUID
    email: EmailStr


class ReactivateRequest(BaseModel):
    workspace_id: UUID
    company_id: UUID | None = None
    reason: str = Field(min_length=1, max_length=500)


class ReactivateResponse(BaseModel):
    workspace_status: str
    company_status: str | None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class MembershipRead(BaseModel):
    workspace_id: UUID
    workspace_name: str
    company_id: UUID | None
    company_display_name: str | None
    status: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    display_name: str
    status: str
    created_at: datetime
    updated_at: datetime


class LoginResponse(BaseModel):
    user: UserRead
    memberships: list[MembershipRead]
    csrf_token: str


class MeResponse(BaseModel):
    user: UserRead
    workspace_id: UUID
    workspace_name: str | None
    company_id: UUID | None
    company_display_name: str | None
    permissions: list[str]
    csrf_token: str
    # TODO-DECISION(OD-22): MFA policy seam (no factor mechanism yet).
    mfa_required: bool = False
    mfa_enforced: bool = False


class WorkspaceSelectionRequest(BaseModel):
    workspace_id: UUID
    company_id: UUID | None = None


class UserInviteRequest(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=200)
    role_codes: list[str] = Field(default_factory=list)


class UserInviteResponse(BaseModel):
    # None for neutral response when email already exists (M-6, INV-25).
    user: UserRead | None
    invite_token: str
    invite_url: str
    expires_at: datetime
    roles: list[str] = Field(default_factory=list)


class AcceptInviteRequest(BaseModel):
    token: str = Field(min_length=10)
    password: str = Field(min_length=1, max_length=256)


class UserStatusRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class RoleRead(BaseModel):
    code: str
    name: str
    permissions: list[str]
    require_mfa: bool = False


class RoleAssignmentRequest(BaseModel):
    role_code: str = Field(min_length=1, max_length=64)
    company_id: UUID | None = None
    reason: str | None = Field(default=None, max_length=500)


class RoleAssignmentRead(BaseModel):
    id: UUID
    role_code: str
    user_id: UUID
    workspace_id: UUID
    company_id: UUID | None
