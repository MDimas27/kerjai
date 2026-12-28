"""role, role_permission, role_assignment tables (FR-002 AC-2/3/4)

Revision ID: 0004_rbac
Revises: 0003_identity_auth
Create Date: 2026-12-28

"""
from alembic import op
import sqlalchemy as sa

revision = "0004_rbac"
down_revision = "0003_identity_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "role",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("is_system", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_role_code", "role", ["code"], unique=True)
    op.create_table(
        "role_permission",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("role_id", sa.Uuid(), sa.ForeignKey("role.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("permission_code", sa.String(length=128), nullable=False),
        sa.UniqueConstraint("role_id", "permission_code", name="uq_role_perm"),
    )
    op.create_index("ix_role_permission_role_id", "role_permission", ["role_id"])
    op.create_index(
        "ix_role_permission_permission_code", "role_permission", ["permission_code"]
    )
    op.create_table(
        "role_assignment",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("app_user.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("role_id", sa.Uuid(), sa.ForeignKey("role.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspace.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("company_id", sa.Uuid(), sa.ForeignKey("company.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "user_id", "role_id", "workspace_id", "company_id", name="uq_role_assignment_scope"
        ),
    )
    op.create_index("ix_role_assignment_user_id", "role_assignment", ["user_id"])
    op.create_index("ix_role_assignment_role_id", "role_assignment", ["role_id"])
    op.create_index("ix_role_assignment_workspace_id", "role_assignment", ["workspace_id"])
    op.create_index("ix_role_assignment_company_id", "role_assignment", ["company_id"])


def downgrade() -> None:
    op.drop_table("role_assignment")
    op.drop_table("role_permission")
    op.drop_table("role")
