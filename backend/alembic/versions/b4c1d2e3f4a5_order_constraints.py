"""order constraints

Revision ID: b4c1d2e3f4a5
Revises: ca18ee537e67
"""
from typing import Sequence, Union

from alembic import op

revision: str = "b4c1d2e3f4a5"
down_revision: Union[str, None] = "ca18ee537e67"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CHECKS = (
    ("ck_users_diet", "users", "diet IN ('veg', 'nonveg', 'jain', 'eggetarian')"),
    ("ck_dishes_veg_type", "dishes", "veg_type IN ('veg', 'egg', 'nonveg')"),
    ("ck_dishes_price", "dishes", "price > 0"),
    ("ck_dishes_spice", "dishes", "spice_level BETWEEN 0 AND 5"),
    ("ck_cart_items_quantity", "cart_items", "quantity BETWEEN 1 AND 20"),
    ("ck_order_items_quantity", "order_items", "quantity BETWEEN 1 AND 20"),
    (
        "ck_orders_status",
        "orders",
        "status IN ('PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY', "
        "'DELIVERED', 'CANCELLED')",
    ),
)


def upgrade() -> None:
    op.drop_index("ix_orders_confirmation_id", table_name="orders")
    op.create_index("ix_orders_confirmation_id", "orders", ["confirmation_id"], unique=True)
    for name, table, condition in CHECKS:
        op.create_check_constraint(name, table, condition)


def downgrade() -> None:
    for name, table, _ in reversed(CHECKS):
        op.drop_constraint(name, table, type_="check")
    op.drop_index("ix_orders_confirmation_id", table_name="orders")
    op.create_index("ix_orders_confirmation_id", "orders", ["confirmation_id"], unique=False)