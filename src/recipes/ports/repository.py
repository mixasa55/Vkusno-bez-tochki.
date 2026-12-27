"""What the service needs from storage. Declared by the consumer."""

from typing import Protocol

from recipes.domain.models import Recipe, RecipeId


class RecipeRepository(Protocol):
    async def add(self, recipe: Recipe) -> None: ...

    async def get(self, recipe_id: RecipeId) -> Recipe | None: ...
