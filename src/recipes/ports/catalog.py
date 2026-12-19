"""Nutrition catalog of ingredients: nutrition per 100 g."""

from typing import Protocol

from recipes.domain.models import IngredientId, Nutrition


class NutritionCatalog(Protocol):
    def nutrition_of(self, ingredient_id: IngredientId) -> Nutrition | None: ...
