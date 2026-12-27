"""indexes."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute("""
-- Most recent usable price list, skipping unsuccessful imports.
CREATE INDEX latest_snapshot ON price_snapshot(valid_until)
 WHERE source_status <> 'failed';
""")


def downgrade() -> None:
    op.execute("""DROP INDEX latest_snapshot""")
