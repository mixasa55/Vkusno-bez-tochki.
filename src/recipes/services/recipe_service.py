"""The create-recipe scenario."""

from collections.abc import Callable
from dataclasses import dataclass

import structlog

from recipes.domain import rules
from recipes.domain.errors import RecipeNotFound
from recipes.domain.models import (
    IngredientId,
    Nutrition,
    Recipe,
    RecipeId,
    RecipeKind,
    RecipeRequest,
)
from recipes.ports.catalog import NutritionCatalog
from recipes.ports.clock import Clock
from recipes.ports.ids import IdGenerator
from recipes.ports.notifier import RecipeNotifier
from recipes.ports.repository import RecipeRepository


@dataclass(frozen=True, slots=True)
class RecipePolicy:
    """Limits that depend on the kind of recipe."""

    max_cooking_time_min: int
    max_kcal_per_portion: float | None = None


PolicyFor = Callable[[RecipeKind], RecipePolicy]


class RecipeService:
    """Creates and reads recipes. Knows nothing about HTTP or SQL."""

    def __init__(
        self,
        repository: RecipeRepository,
        catalog: NutritionCatalog,
        clock: Clock,
        ids: IdGenerator,
        notifier: RecipeNotifier,
        policy_for: PolicyFor,
    ) -> None:
        self._repository = repository
        self._catalog = catalog
        self._clock = clock
        self._ids = ids
        self._notifier = notifier
        self._policy_for = policy_for

    async def create(self, request: RecipeRequest) -> Recipe:
        policy = self._policy_for(request.kind)

        rules.require_known_ingredients(
            request.ingredients,
            lambda ingredient_id: self._catalog.nutrition_of(ingredient_id) is not None,
        )
        rules.require_cooking_time_at_most(request.cooking_time, policy.max_cooking_time_min)

        recipe = Recipe(
            id=self._ids.next_id(),
            title=request.title,
            kind=request.kind,
            servings=request.servings,
            cooking_time=request.cooking_time,
            ingredients=request.ingredients,
            steps=request.steps,
            created_at=self._clock.now(),
        )

        portion = recipe.portion_nutrition(self._nutrition_by_ingredient(recipe))
        rules.require_kcal_at_most(portion, policy.max_kcal_per_portion)

        await self._repository.add(recipe)
        self._notifier.recipe_created(recipe.id, recipe.title)

        structlog.get_logger().info(
            "recipe_created",
            recipe_id=recipe.id,
            kind=recipe.kind,
            servings=recipe.servings.count,
        )
        return recipe

    async def get(self, recipe_id: RecipeId) -> Recipe:
        recipe = await self._repository.get(recipe_id)
        if recipe is None:
            raise RecipeNotFound(f"recipe {recipe_id} not found")
        return recipe

    def _nutrition_by_ingredient(self, recipe: Recipe) -> dict[IngredientId, Nutrition]:
        result: dict[IngredientId, Nutrition] = {}
        for item in recipe.ingredients:
            nutrition = self._catalog.nutrition_of(item.ingredient_id)
            if nutrition is not None:
                result[item.ingredient_id] = nutrition
        return result
