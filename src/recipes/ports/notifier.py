"""Outgoing notification about a new recipe."""

from typing import Protocol

from recipes.domain.models import RecipeId


class RecipeNotifier(Protocol):
    """The method is named after the event, not `send(text)`.

    The service reports the fact; how to tell about it is decided
    by the implementation.
    """

    def recipe_created(self, recipe_id: RecipeId, title: str) -> None: ...
