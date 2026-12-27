"""price events."""

from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    op.execute("""
CREATE TABLE outbox (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 snapshot_id uuid NOT NULL UNIQUE REFERENCES price_snapshot ON DELETE CASCADE,
 created_at timestamptz NOT NULL DEFAULT now(),
 sent_at timestamptz
);
-- Relay oldest committed events first.
CREATE INDEX pending_price_events ON outbox(created_at) WHERE sent_at IS NULL;
CREATE TABLE processed_event (
 id uuid PRIMARY KEY,
 processed_at timestamptz NOT NULL DEFAULT now()
);
CREATE FUNCTION enqueue_snapshot() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 INSERT INTO outbox(snapshot_id) VALUES(NEW.id);
 RETURN NEW;
END $$;
CREATE TRIGGER price_event AFTER INSERT ON price_snapshot
 FOR EACH ROW EXECUTE FUNCTION enqueue_snapshot();
""")


def downgrade() -> None:
    op.execute("""
DROP TRIGGER price_event ON price_snapshot;
DROP FUNCTION enqueue_snapshot();
DROP TABLE outbox,processed_event
""")
