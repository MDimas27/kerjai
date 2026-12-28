"""app_user, membership, user_session, invite_token tables (FR-002, FR-003)

Revision ID: 0003_identity_auth
Revises: 0002_workspace_company_branch
Create Date: 2026-12-28

"""
from alembic import op
import sqlalchemy as sa

revision = "0003_identity_auth"
down_revision = "0002_workspace_company_branch"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "app_user",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("display_name", sa.String(length=200), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_app_user_email", "app_user", ["email"], unique=True)

    op.create_table(
        "membership",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("app_user.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspace.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("company_id", sa.Uuid(), sa.ForeignKey("company.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "user_id", "workspace_id", "company_id", name="uq_membership_user_scope"
        ),
    )
    op.create_index("ix_membership_user_id", "membership", ["user_id"])
    op.create_index("ix_membership_workspace_id", "membership", ["workspace_id"])
    op.create_index("ix_membership_company_id", "membership", ["company_id"])

    op.create_table(
        "user_session",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("app_user.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspace.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("company_id", sa.Uuid(), sa.ForeignKey("company.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("branch_id", sa.Uuid(), sa.ForeignKey("branch.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("csrf_token", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.String(length=64), nullable=True),
    )
    op.create_index("ix_user_session_user_id", "user_session", ["user_id"])
    op.create_index("ix_user_session_workspace_id", "user_session", ["workspace_id"])
    op.create_index("ix_user_session_company_id", "user_session", ["company_id"])
    op.create_index("ix_user_session_token_hash", "user_session", ["token_hash"], unique=True)

    op.create_table(
        "invite_token",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("app_user.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_invite_token_user_id", "invite_token", ["user_id"])
    op.create_index("ix_invite_token_token_hash", "invite_token", ["token_hash"], unique=True)


def downgrade() -> None:
    op.drop_table("invite_token")
    op.drop_table("user_session")
    op.drop_table("membership")
    op.drop_table("app_user")
