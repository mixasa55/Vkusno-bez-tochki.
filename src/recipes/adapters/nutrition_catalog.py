"""Nutrition catalog of ingredients: nutrition per 100 g."""

from collections.abc import Mapping

from recipes.domain.models import IngredientId, Nutrition

# Stand-in until М10 loads the catalog by script (ЛР 4Б). Values are per 100 g.
DEFAULT_NUTRITION: dict[IngredientId, Nutrition] = {
    IngredientId("ing-chicken"): Nutrition(kcal=165, protein_g=31, fat_g=3.6, carbs_g=0),
    IngredientId("ing-rice"): Nutrition(kcal=130, protein_g=2.7, fat_g=0.3, carbs_g=28),
    IngredientId("ing-oil"): Nutrition(kcal=884, protein_g=0, fat_g=100, carbs_g=0),
}


class InMemoryNutritionCatalog:
    """The catalog kept in a dictionary until the database appears."""

    def __init__(self, nutrition: Mapping[IngredientId, Nutrition] | None = None) -> None:
        self._nutrition: dict[IngredientId, Nutrition] = dict(
            DEFAULT_NUTRITION if nutrition is None else nutrition
        )

    def nutrition_of(self, ingredient_id: IngredientId) -> Nutrition | None:
        return self._nutrition.get(ingredient_id)
