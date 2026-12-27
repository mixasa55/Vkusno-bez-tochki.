"""Storage in memory. Used until М09 introduces PostgreSQL."""

from recipes.domain.models import Recipe, RecipeId


class InMemoryRecipeRepository:
    """A working implementation, not a test double: an instance lives per process."""

    def __init__(self) -> None:
        self._recipes: dict[RecipeId, Recipe] = {}

    async def add(self, recipe: Recipe) -> None:
        self._recipes[recipe.id] = recipe

    async def get(self, recipe_id: RecipeId) -> Recipe | None:
        return self._recipes.get(recipe_id)
