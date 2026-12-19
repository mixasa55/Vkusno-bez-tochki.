"""Adapter over a PostgreSQL connection. Implemented in М09.

Declared now so that the shape of the boundary is fixed: the service
depends on RecipeRepository and will not change when storage does.
The methods become async together with the async driver in М09.
"""

from recipes.domain.models import Recipe, RecipeId


class PostgresRecipeRepository:
    """Placeholder: not wired in the composition root and not used in tests.

    Raising NotImplementedError violates the Liskov substitution principle,
    so the class stays a marked stub until М09.
    """

    def __init__(self, connection: object) -> None:
        self._connection = connection

    def add(self, recipe: Recipe) -> None:
        raise NotImplementedError("М09")

    def get(self, recipe_id: RecipeId) -> Recipe | None:
        raise NotImplementedError("М09")
