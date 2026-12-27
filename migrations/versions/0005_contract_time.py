"""contract time."""

from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.execute("""
DROP TRIGGER mirror_time ON recipe;
ALTER TABLE recipe DROP COLUMN minutes;
""")


def downgrade() -> None:
    op.execute("""
-- Restores the old interface and current values, not the history of edits.
ALTER TABLE recipe ADD COLUMN minutes int CHECK(minutes>0);
UPDATE recipe SET minutes=cooking_time_min;
ALTER TABLE recipe ALTER COLUMN minutes SET NOT NULL;
CREATE TRIGGER mirror_time BEFORE INSERT OR UPDATE ON recipe
 FOR EACH ROW EXECUTE FUNCTION mirror_time();
""")
