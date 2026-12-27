"""Read-side queries with bounded round-trips."""

import asyncpg

from recipes.ports.cache import PriceCache

SEARCH = """
WITH candidates AS (
 SELECT recipe_id FROM recipe_ingredient ri JOIN ingredient i ON ri.ingredient_id=i.id
 WHERE i.name=ANY($1::text[]) GROUP BY recipe_id HAVING count(*)=cardinality($1)
), ranked AS (
 SELECT r.id,r.title,r.kind,r.servings,r.cooking_time_min,count(*) AS size,
 CASE WHEN count(i.kcal)=count(*) THEN sum(i.kcal*ri.amount_g)/(100.0*r.servings) END kcal,
 sum(i.protein_g*ri.amount_g)/(100.0*r.servings) protein,
 sum(i.fat_g*ri.amount_g)/(100.0*r.servings) fat,
 sum(i.carbs_g*ri.amount_g)/(100.0*r.servings) carbs
 FROM candidates c JOIN recipe r ON r.id=c.recipe_id
 JOIN recipe_ingredient ri ON ri.recipe_id=r.id JOIN ingredient i ON i.id=ri.ingredient_id
 WHERE NOT r.is_deleted AND r.owner_id IS NULL GROUP BY r.id
), filtered AS (
 SELECT * FROM ranked WHERE ($2::float8 IS NULL OR kcal<=$2)
 AND ($3::float8 IS NULL OR (kcal IS NOT NULL AND protein>=$3))
 AND ($4::float8 IS NULL OR kcal>=$4)
 AND ($5::float8 IS NULL OR (kcal IS NOT NULL AND protein<=$5))
), page AS (
 SELECT * FROM filtered ORDER BY size,title,id LIMIT $6 OFFSET $7
)
SELECT p.*,tot.total FROM (SELECT count(*) total FROM filtered) tot LEFT JOIN page p ON true
ORDER BY p.size,p.title,p.id
"""
COMPOSITION = """SELECT ri.recipe_id,i.id,i.name,ri.amount_g
 FROM recipe_ingredient ri
JOIN ingredient i ON ri.ingredient_id=i.id WHERE ri.recipe_id=ANY($1::uuid[])
 ORDER BY ri.position"""
PRICES = """
WITH latest AS (
 SELECT * FROM price_snapshot WHERE source_status<>'failed' AND collected_at<=now()
 AND valid_until>now() ORDER BY collected_at DESC LIMIT 1
)
SELECT s.id,s.name,s.latitude,s.longitude,sp.ingredient_id,p.value::float8,
 l.collected_at,l.valid_until
 FROM latest l JOIN price p ON p.snapshot_id=l.id
 JOIN store_product sp ON sp.id=p.store_product_id JOIN store s ON s.id=sp.store_id
 WHERE s.is_active ORDER BY s.name,sp.ingredient_id
"""


async def offers(conn: asyncpg.Connection, cache: PriceCache | None) -> list[dict]:
    if cache:
        result = await cache.read()
        if result is not None:
            return result
    rows = [dict(row) for row in await conn.fetch(PRICES)]
    if cache:
        await cache.write(rows)
    return rows
