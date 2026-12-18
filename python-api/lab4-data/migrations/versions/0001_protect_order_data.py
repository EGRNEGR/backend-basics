"""Запрет отрицательного остатка товара."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_products_stock_nonnegative", "products", "stock >= 0"
    )


def downgrade() -> None:
    op.drop_constraint("ck_products_stock_nonnegative", "products", type_="check")
