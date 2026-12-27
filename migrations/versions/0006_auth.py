"""auth."""

from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    op.execute("""
CREATE TABLE account (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 login text UNIQUE NOT NULL CHECK(btrim(login)<>''),
 password_hash text NOT NULL CHECK(password_hash LIKE '$argon2id$%'),
 role text NOT NULL CHECK(role IN ('author','reader'))
);
CREATE TABLE login_session (
 id uuid PRIMARY KEY, account_id uuid NOT NULL REFERENCES account ON DELETE CASCADE,
 refresh_id uuid NOT NULL, expires_at timestamptz NOT NULL
);
ALTER TABLE recipe ADD COLUMN owner_id uuid REFERENCES account ON DELETE RESTRICT;
""")


def downgrade() -> None:
    op.execute("""
-- Do not accidentally publish drafts on rollback.
UPDATE recipe SET is_deleted=true WHERE owner_id IS NOT NULL;
ALTER TABLE recipe DROP COLUMN owner_id;
DROP TABLE login_session, account
""")
