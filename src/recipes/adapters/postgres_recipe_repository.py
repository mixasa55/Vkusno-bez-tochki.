"""SQL adapter. The caller owns the transaction."""

from uuid import UUID

import asyncpg

from recipes.domain.errors import RecipeConflict, UnknownIngredient
from recipes.domain.models import (
    CookingStep,
    CookingTime,
    IngredientId,
    Nutrition,
    Recipe,
    RecipeId,
    RecipeIngredient,
    RecipeKind,
    Servings,
)
from recipes.services.ownership import require_visible

INSERT = """INSERT INTO recipe(id,title,kind,servings,cooking_time_min,created_at)
VALUES($1,$2,$3,$4,$5,$6)"""
ADD_ITEM = """INSERT INTO recipe_ingredient(recipe_id,ingredient_id,position,amount_g)
VALUES($1,$2,$3,$4)"""
ADD_STEP = "INSERT INTO cooking_step VALUES($1,$2,$3)"
GET = "SELECT * FROM recipe WHERE id=$1 AND NOT is_deleted"
ITEMS = "SELECT * FROM recipe_ingredient WHERE recipe_id=ANY($1::uuid[]) ORDER BY position"
STEPS = "SELECT * FROM cooking_step WHERE recipe_id=ANY($1::uuid[]) ORDER BY position"
CATALOG = "SELECT * FROM ingredient"


async def catalog(conn: asyncpg.Connection) -> dict[IngredientId, Nutrition]:
    return {
        IngredientId(r["id"]): Nutrition(r["kcal"], r["protein_g"], r["fat_g"], r["carbs_g"])
        for r in await conn.fetch(CATALOG)
        if r["kcal"] is not None
    }


class PostgresRecipeRepository:
    def __init__(self, connection: asyncpg.Connection, viewer: str | None = None) -> None:
        self.conn = connection
        self.viewer = viewer

    async def add(self, recipe: Recipe) -> None:
        try:
            await self.conn.execute(
                INSERT,
                recipe.id,
                recipe.title,
                recipe.kind.value,
                recipe.servings.count,
                recipe.cooking_time.minutes,
                recipe.created_at,
            )
            await self.conn.executemany(
                ADD_ITEM,
                [
                    (recipe.id, i.ingredient_id, n, i.amount_g)
                    for n, i in enumerate(recipe.ingredients, 1)
                ],
            )
            await self.conn.executemany(
                ADD_STEP, [(recipe.id, s.position, s.instruction) for s in recipe.steps]
            )
        except asyncpg.UniqueViolationError as exc:
            raise RecipeConflict("Рецепт уже существует") from exc
        except asyncpg.ForeignKeyViolationError as exc:
            raise UnknownIngredient("Ингредиент не найден") from exc

    async def get(self, recipe_id: RecipeId) -> Recipe | None:
        try:
            key = UUID(recipe_id)
        except ValueError:
            return None
        row = await self.conn.fetchrow(GET, key)
        if not row:
            return None
        require_visible(str(row["owner_id"]) if row["owner_id"] else None, self.viewer)
        items = await self.conn.fetch(ITEMS, [key])
        steps = await self.conn.fetch(STEPS, [key])
        return Recipe(
            recipe_id,
            row["title"],
            RecipeKind(row["kind"]),
            Servings(row["servings"]),
            CookingTime(row["cooking_time_min"]),
            tuple(RecipeIngredient(IngredientId(i["ingredient_id"]), i["amount_g"]) for i in items),
            tuple(CookingStep(s["position"], s["instruction"]) for s in steps),
            row["created_at"],
        )
