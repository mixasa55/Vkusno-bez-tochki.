"""expand time."""

from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.execute("""
ALTER TABLE recipe ADD COLUMN cooking_time_min int CHECK(cooking_time_min>0);
UPDATE recipe SET cooking_time_min=minutes;
ALTER TABLE recipe ALTER COLUMN cooking_time_min SET NOT NULL;
CREATE FUNCTION mirror_time() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.cooking_time_min IS NULL OR
    (TG_OP='UPDATE' AND NEW.minutes IS DISTINCT FROM OLD.minutes) THEN
    NEW.cooking_time_min:=NEW.minutes;
 ELSE
    NEW.minutes:=NEW.cooking_time_min;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER mirror_time BEFORE INSERT OR UPDATE ON recipe
 FOR EACH ROW EXECUTE FUNCTION mirror_time();
""")


def downgrade() -> None:
    op.execute(
        """DROP TRIGGER mirror_time ON recipe;
        DROP FUNCTION mirror_time();
        ALTER TABLE recipe DROP COLUMN cooking_time_min"""
    )
