"""recipe ingredient."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.execute("""
CREATE TABLE recipe_ingredient (
 recipe_id uuid REFERENCES recipe ON DELETE CASCADE,
 ingredient_id text REFERENCES ingredient ON DELETE RESTRICT,
 position int NOT NULL CHECK(position>0),
 amount_g float8 NOT NULL CHECK(amount_g>0 AND amount_g<'Infinity'),
 PRIMARY KEY(recipe_id,ingredient_id), UNIQUE(recipe_id,position)
);
-- Find candidate recipes by product, in reverse order to the primary key.
CREATE INDEX by_product ON recipe_ingredient(ingredient_id,recipe_id);
""")


def downgrade() -> None:
    op.execute("""DROP TABLE recipe_ingredient""")
