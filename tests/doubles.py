"""Hand-written test doubles. Conformance to the protocols is checked by mypy."""

from datetime import datetime

from recipes.domain.models import IngredientId, Nutrition, RecipeId


class FixedClock:
    """Stub: returns the moment given to it."""

    def __init__(self, moment: datetime) -> None:
        self._moment = moment

    def now(self) -> datetime:
        return self._moment


class SequentialIds:
    """Stub: predictable identifiers r-1, r-2, …"""

    def __init__(self) -> None:
        self._counter = 0

    def next_id(self) -> RecipeId:
        self._counter += 1
        return RecipeId(f"r-{self._counter}")


class SpyNotifier:
    """Spy: records calls so that the test can assert on them."""

    def __init__(self) -> None:
        self.notified: list[tuple[RecipeId, str]] = []

    def recipe_created(self, recipe_id: RecipeId, title: str) -> None:
        self.notified.append((recipe_id, title))


class FixedCatalog:
    """Stub: returns the nutrition given to it, `None` for unknown ingredients."""

    def __init__(self, nutrition: dict[IngredientId, Nutrition]) -> None:
        self._nutrition = nutrition

    def nutrition_of(self, ingredient_id: IngredientId) -> Nutrition | None:
        return self._nutrition.get(ingredient_id)


CHICKEN = Nutrition(kcal=165, protein_g=31, fat_g=3.6, carbs_g=0)
RICE = Nutrition(kcal=130, protein_g=2.7, fat_g=0.3, carbs_g=28)
# Exactly 500 kcal per 100 g: lets a test hit the fitness limit on the nose.
EXACT_500 = Nutrition(kcal=500, protein_g=10, fat_g=10, carbs_g=60)
