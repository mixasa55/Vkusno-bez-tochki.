"""initial schema."""

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.execute("""
CREATE TABLE recipe (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 title varchar(200) NOT NULL CHECK(btrim(title)<>''),
 kind text NOT NULL CHECK(kind IN ('everyday','fitness')),
 servings int NOT NULL CHECK(servings>0),
 minutes int NOT NULL CHECK(minutes>0),
 is_deleted boolean NOT NULL DEFAULT false,
 created_at timestamptz NOT NULL DEFAULT now()
);
-- A gap in step positions and an empty composition require aggregate validation.
CREATE TABLE cooking_step (
 recipe_id uuid REFERENCES recipe ON DELETE CASCADE,
 position int CHECK(position>0),
 instruction text NOT NULL CHECK(btrim(instruction)<>''),
 PRIMARY KEY(recipe_id,position)
);
CREATE TABLE ingredient (
 id varchar(64) PRIMARY KEY CHECK(btrim(id)<>''),
 name text UNIQUE NOT NULL CHECK(btrim(name)<>''),
 kcal real CHECK(kcal BETWEEN 0 AND 1000),
 protein_g real CHECK(protein_g BETWEEN 0 AND 100),
 fat_g real CHECK(fat_g BETWEEN 0 AND 100),
 carbs_g real CHECK(carbs_g BETWEEN 0 AND 100),
 CHECK(num_nonnulls(kcal,protein_g,fat_g,carbs_g) IN (0,4))
);
CREATE TABLE store (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 name text UNIQUE NOT NULL CHECK(btrim(name)<>''),
 latitude float8 NOT NULL CHECK(latitude BETWEEN -90 AND 90),
 longitude float8 NOT NULL CHECK(longitude BETWEEN -180 AND 180),
 is_active boolean NOT NULL DEFAULT true
);
CREATE TABLE store_product (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 store_id uuid NOT NULL REFERENCES store ON DELETE RESTRICT,
 ingredient_id text NOT NULL REFERENCES ingredient ON DELETE RESTRICT,
 title text NOT NULL CHECK(btrim(title)<>''),
 UNIQUE(store_id,ingredient_id)
);
CREATE TABLE price_snapshot (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 collected_at timestamptz NOT NULL,
 valid_until timestamptz NOT NULL CHECK(valid_until=collected_at+interval '1 hour'),
 source_status text NOT NULL CHECK(source_status IN ('ok','partial','failed'))
);
CREATE TABLE price (
 snapshot_id uuid REFERENCES price_snapshot ON DELETE CASCADE,
 store_product_id uuid REFERENCES store_product ON DELETE RESTRICT,
 value numeric(10,2) NOT NULL CHECK(value>=0 AND value <> 'NaN'),
 currency text NOT NULL DEFAULT 'RUB' CHECK(currency='RUB'),
 PRIMARY KEY(snapshot_id,store_product_id)
);
""")


def downgrade() -> None:
    op.execute(
        """DROP TABLE price, price_snapshot, store_product,
        store, ingredient, cooking_step, recipe"""
    )
