"""uom, uom_conversion, currency, warehouse, item, customer, supplier, tax_code (FR-004)

Revision ID: 0005_master_data
Revises: 0004_rbac
Create Date: 2026-12-28

"""
from alembic import op
import sqlalchemy as sa

revision = "0005_master_data"
down_revision = "0004_rbac"
branch_labels = None
depends_on = None


def _tenant_base_cols() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def _tenant_cols(code_len: int = 64) -> list[sa.Column]:
    base = _tenant_base_cols()
    return [
        base[0],
        base[1],
        base[2],
        base[3],
        sa.Column("code", sa.String(length=code_len), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        base[4],
        base[5],
        base[6],
    ]


def _tenant_indexes(table: str) -> None:
    op.create_index(f"ix_{table}_workspace_id", table, ["workspace_id"])
    op.create_index(f"ix_{table}_company_id", table, ["company_id"])
    op.create_index(f"ix_{table}_branch_id", table, ["branch_id"])


def _unique_code(name: str) -> sa.UniqueConstraint:
    return sa.UniqueConstraint("workspace_id", "company_id", "code", name=name)


def upgrade() -> None:
    op.create_table("uom", *_tenant_cols(), _unique_code("uq_uom_code"))
    _tenant_indexes("uom")

    op.create_table(
        "uom_conversion",
        *_tenant_base_cols(),
        sa.Column(
            "from_uom_id", sa.Uuid(), sa.ForeignKey("uom.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column(
            "to_uom_id", sa.Uuid(), sa.ForeignKey("uom.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column("factor", sa.Numeric(18, 6), nullable=False),
        sa.UniqueConstraint(
            "workspace_id",
            "company_id",
            "from_uom_id",
            "to_uom_id",
            name="uq_uom_conversion",
        ),
    )
    _tenant_indexes("uom_conversion")

    op.create_table("currency", *_tenant_cols(code_len=3), _unique_code("uq_currency_code"))
    _tenant_indexes("currency")

    op.create_table(
        "warehouse",
        *_tenant_cols(),
        sa.Column("address", sa.Text(), nullable=True),
        _unique_code("uq_warehouse_code"),
    )
    _tenant_indexes("warehouse")

    op.create_table(
        "item",
        *_tenant_cols(),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "base_uom_id", sa.Uuid(), sa.ForeignKey("uom.id", ondelete="RESTRICT"), nullable=False
        ),
        _unique_code("uq_item_code"),
    )
    _tenant_indexes("item")

    for table in ("customer", "supplier"):
        op.create_table(
            table,
            *_tenant_cols(),
            sa.Column("email", sa.String(length=320), nullable=True),
            sa.Column("phone", sa.String(length=64), nullable=True),
            sa.Column("address", sa.Text(), nullable=True),
            _unique_code(f"uq_{table}_code"),
        )
        _tenant_indexes(table)

    op.create_table("tax_code", *_tenant_cols(), _unique_code("uq_tax_code_code"))
    _tenant_indexes("tax_code")


def downgrade() -> None:
    op.drop_table("tax_code")
    op.drop_table("supplier")
    op.drop_table("customer")
    op.drop_table("item")
    op.drop_table("warehouse")
    op.drop_table("currency")
    op.drop_table("uom_conversion")
    op.drop_table("uom")
