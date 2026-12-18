"""seed demo room

Revision ID: 0002
Revises: 0001
Create Date: 2026-01-01 00:00:01

"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

rooms = sa.table(
    "rooms",
    sa.column("id", sa.Integer),
    sa.column("name", sa.String),
    sa.column("capacity", sa.Integer),
)


def upgrade() -> None:
    op.bulk_insert(
        rooms,
        [{"id": 1, "name": "Эверест", "capacity": 6}],
    )
    # bulk_insert передаёт id=1 напрямую и не двигает сиквенс rooms_id_seq,
    # без этого следующая комната, добавленная без явного id, тоже получит id=1
    op.execute("SELECT setval('rooms_id_seq', (SELECT MAX(id) FROM rooms))")


def downgrade() -> None:
    op.execute(rooms.delete().where(rooms.c.id == 1))
