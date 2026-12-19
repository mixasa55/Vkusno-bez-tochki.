"""What the service needs from storage. Declared by the consumer."""

from typing import Protocol

from recipes.domain.models import Recipe, RecipeId


class RecipeRepository(Protocol):
    def add(self, recipe: Recipe) -> None: ...

    def get(self, recipe_id: RecipeId) -> Recipe | None: ...
