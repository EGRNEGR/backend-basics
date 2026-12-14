from alembic import op

revision = "001_booking"
down_revision = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute("""
        CREATE TABLE users (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            username varchar(64) NOT NULL UNIQUE,
            password_hash text NOT NULL,
            is_admin boolean NOT NULL DEFAULT false
        )
    """)
    op.execute("""
        CREATE TABLE tokens (
            digest bytea PRIMARY KEY,
            user_id bigint NOT NULL REFERENCES users,
            expires_at timestamptz NOT NULL DEFAULT now() + interval '12 hours'
        )
    """)
    op.execute("CREATE INDEX tokens_expiry ON tokens (expires_at)")
    op.execute("""
        CREATE TABLE resources (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            name varchar(120) NOT NULL,
            capacity integer NOT NULL CHECK (capacity BETWEEN 1 AND 500),
            is_active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX resources_activity ON resources (is_active, id)")
    op.execute("""
        CREATE TABLE bookings (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            resource_id bigint NOT NULL REFERENCES resources,
            user_id bigint NOT NULL REFERENCES users,
            starts_at timestamptz NOT NULL,
            ends_at timestamptz NOT NULL,
            status text NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'confirmed', 'cancelled')),
            comment varchar(500),
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            calendar_data_stale boolean NOT NULL,
            idem_key uuid NOT NULL,
            UNIQUE (user_id, idem_key),
            CHECK (ends_at - starts_at BETWEEN interval '15 minutes' AND interval '8 hours'),
            CONSTRAINT no_overlap EXCLUDE USING gist (
                resource_id WITH =,
                tstzrange(starts_at, ends_at, '[)') WITH &&
            ) WHERE (status <> 'cancelled')
        )
    """)
    op.execute("CREATE INDEX by_start ON bookings (user_id, starts_at, id)")
    op.execute("CREATE INDEX by_creation ON bookings (user_id, created_at, id)")
    op.execute("CREATE INDEX by_room ON bookings (user_id, resource_id, starts_at, id)")
    op.execute("CREATE INDEX by_state ON bookings (user_id, status, starts_at, id)")
    op.execute("CREATE INDEX pending_age ON bookings (created_at) WHERE status = 'pending'")


def downgrade():
    for table in ("bookings", "resources", "tokens", "users"):
        op.execute(f"DROP TABLE {table}")
