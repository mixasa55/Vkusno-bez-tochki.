import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import asyncpg
import pytest

from recipes.adapters.postgres_recipe_repository import PostgresRecipeRepository, catalog
from recipes.domain.errors import RecipeConflict
from recipes.domain.models import (
    CookingStep,
    CookingTime,
    IngredientId,
    Recipe,
    RecipeId,
    RecipeIngredient,
    RecipeKind,
    Servings,
)


def sample():
    return Recipe(
        RecipeId(str(uuid4())),
        "Курица",
        RecipeKind.EVERYDAY,
        Servings(2),
        CookingTime(35),
        (RecipeIngredient(IngredientId("ing-chicken"), 200),),
        (CookingStep(1, "Приготовьте"),),
        datetime.now(UTC),
    )


async def test_racing_writes(database):
    item = sample()
    async with asyncpg.create_pool(database, min_size=2) as pool:

        async def submit():
            try:
                async with pool.acquire() as db, db.transaction():
                    await PostgresRecipeRepository(db).add(item)
                return True
            except RecipeConflict:
                return False

        assert sorted(await asyncio.gather(submit(), submit())) == [False, True]
        async with pool.acquire() as db:
            assert await PostgresRecipeRepository(db).get(item.id) == item
            assert item.portion_nutrition(await catalog(db)).kcal == 165
            await db.execute("DELETE FROM recipe WHERE id=$1", item.id)


@pytest.mark.parametrize(
    ("offset", "valid"),
    [(-1, False), (0, True), (1, True), (3599, True), (3600, False), (3601, False)],
)
async def test_snapshot_window(database, offset, valid):
    db = await asyncpg.connect(database)
    tx = db.transaction()
    await tx.start()
    try:
        assert (
            await db.fetchval(
                """WITH snapshot AS (
        INSERT INTO price_snapshot(collected_at,valid_until,source_status)
        VALUES(now(),now()+interval '1 hour','ok') RETURNING *)
        SELECT tstzrange(collected_at,valid_until,'[)') @> (now()+$1*interval '1 second')
        FROM snapshot""",
                offset,
            )
            is valid
        )
    finally:
        await tx.rollback()
        await db.close()
