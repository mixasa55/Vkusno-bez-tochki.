"""idempotency."""

from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    op.execute("""
CREATE TABLE submission (
 owner_id uuid REFERENCES account ON DELETE CASCADE, key uuid,
 fingerprint text NOT NULL, response jsonb NOT NULL,
 expires_at timestamptz NOT NULL DEFAULT (now()+interval '24 hours'),
 PRIMARY KEY(owner_id,key)
);
""")


def downgrade() -> None:
    op.execute("""DROP TABLE submission""")
