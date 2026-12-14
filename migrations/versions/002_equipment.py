from alembic import op

revision = "002_equipment"
down_revision = "001_booking"


def upgrade():
    op.execute("""
        CREATE TABLE equipment (
            resource_id bigint NOT NULL REFERENCES resources,
            kind text NOT NULL CHECK (kind IN ('projector', 'board', 'video')),
            PRIMARY KEY (resource_id, kind)
        )
    """)
    op.execute("CREATE INDEX by_kind ON equipment (kind, resource_id)")


def downgrade():
    op.execute("DROP TABLE equipment")
