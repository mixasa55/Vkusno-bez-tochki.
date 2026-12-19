"""Identifier generation as a seam."""

from typing import Protocol

from recipes.domain.models import RecipeId


class IdGenerator(Protocol):
    def next_id(self) -> RecipeId: ...
