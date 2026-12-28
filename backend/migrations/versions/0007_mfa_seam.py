"""role.require_mfa seam (FR-003 AC-3; TODO-DECISION(OD-22))

Revision ID: 0007_mfa_seam
Revises: 0006_master_import
Create Date: 2026-12-28

"""
from alembic import op
import sqlalchemy as sa

revision = "0007_mfa_seam"
down_revision = "0006_master_import"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "role",
        sa.Column("require_mfa", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    with op.batch_alter_table("role") as batch:
        batch.drop_column("require_mfa")
