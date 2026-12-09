"""Update products pricing/threshold fields and add inventory_movements ledger.

Revision ID: 0002_inventory_module
Revises: 0001_initial_foundation
Create Date: 2026-12-09 15:50:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_inventory_module"
down_revision: str | Sequence[str] | None = "0001_initial_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Preserve existing product pricing and threshold data while aligning column names
    op.drop_constraint(
        op.f("ck_products_unit_price_non_negative"), "products", type_="check"
    )
    op.drop_constraint(
        op.f("ck_products_reorder_level_non_negative"), "products", type_="check"
    )

    op.alter_column(
        "products",
        "unit_price",
        new_column_name="selling_price",
        existing_type=sa.Numeric(precision=12, scale=2),
        existing_nullable=False,
    )
    op.alter_column(
        "products",
        "reorder_level",
        new_column_name="minimum_stock_level",
        existing_type=sa.Integer(),
        existing_nullable=False,
    )
    op.add_column(
        "products",
        sa.Column(
            "purchase_price",
            sa.Numeric(precision=12, scale=2),
            server_default="0.00",
            nullable=False,
        ),
    )

    op.create_check_constraint(
        "purchase_price_non_negative", "products", "purchase_price >= 0"
    )
    op.create_check_constraint(
        "selling_price_non_negative", "products", "selling_price >= 0"
    )
    op.create_check_constraint(
        "minimum_stock_level_non_negative", "products", "minimum_stock_level >= 0"
    )

    op.create_table(
        "inventory_movements",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("product_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("performed_by_user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("movement_type", sa.String(length=32), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("previous_stock", sa.Integer(), nullable=False),
        sa.Column("new_stock", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("reference_type", sa.String(length=64), nullable=True),
        sa.Column("reference_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "movement_type IN ('initial_stock', 'stock_in', 'stock_out', 'order_deduction', 'adjustment')",
            name=op.f("ck_inventory_movements_valid_movement_type"),
        ),
        sa.CheckConstraint(
            "quantity > 0", name=op.f("ck_inventory_movements_quantity_positive")
        ),
        sa.CheckConstraint(
            "previous_stock >= 0",
            name=op.f("ck_inventory_movements_previous_stock_non_negative"),
        ),
        sa.CheckConstraint(
            "new_stock >= 0",
            name=op.f("ck_inventory_movements_new_stock_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["business_id"],
            ["businesses.id"],
            name=op.f("fk_inventory_movements_business_id_businesses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["performed_by_user_id"],
            ["business_users.id"],
            name=op.f("fk_inventory_movements_performed_by_user_id_business_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name=op.f("fk_inventory_movements_product_id_products"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_inventory_movements")),
    )
    op.create_index(
        op.f("ix_inventory_movements_business_id"),
        "inventory_movements",
        ["business_id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_movements_business_product_created",
        "inventory_movements",
        ["business_id", "product_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_inventory_movements_performed_by_user_id"),
        "inventory_movements",
        ["performed_by_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_inventory_movements_product_id"),
        "inventory_movements",
        ["product_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_inventory_movements_product_id"), table_name="inventory_movements")
    op.drop_index(
        op.f("ix_inventory_movements_performed_by_user_id"),
        table_name="inventory_movements",
    )
    op.drop_index(
        "ix_inventory_movements_business_product_created",
        table_name="inventory_movements",
    )
    op.drop_index(op.f("ix_inventory_movements_business_id"), table_name="inventory_movements")
    op.drop_table("inventory_movements")

    op.drop_constraint(
        op.f("ck_products_minimum_stock_level_non_negative"), "products", type_="check"
    )
    op.drop_constraint(
        op.f("ck_products_selling_price_non_negative"), "products", type_="check"
    )
    op.drop_constraint(
        op.f("ck_products_purchase_price_non_negative"), "products", type_="check"
    )

    op.drop_column("products", "purchase_price")
    op.alter_column(
        "products",
        "minimum_stock_level",
        new_column_name="reorder_level",
        existing_type=sa.Integer(),
        existing_nullable=False,
    )
    op.alter_column(
        "products",
        "selling_price",
        new_column_name="unit_price",
        existing_type=sa.Numeric(precision=12, scale=2),
        existing_nullable=False,
    )

    op.create_check_constraint("reorder_level_non_negative", "products", "reorder_level >= 0")
    op.create_check_constraint("unit_price_non_negative", "products", "unit_price >= 0")
