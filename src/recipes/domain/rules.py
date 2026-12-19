"""Recipe rules. Pure functions of their arguments."""

from collections.abc import Callable, Iterable

from recipes.domain.errors import (
    CookingTimeTooLong,
    KcalLimitExceeded,
    UnknownIngredient,
)
from recipes.domain.models import (
    CookingTime,
    IngredientId,
    PortionNutrition,
    RecipeIngredient,
)


def require_known_ingredients(
    ingredients: Iterable[RecipeIngredient],
    is_known: Callable[[IngredientId], bool],
) -> None:
    """Every ingredient must exist in the nutrition catalog."""
    for item in ingredients:
        if not is_known(item.ingredient_id):
            raise UnknownIngredient(f"ingredient {item.ingredient_id} is unknown")


def require_cooking_time_at_most(cooking_time: CookingTime, limit_minutes: int) -> None:
    if cooking_time.minutes > limit_minutes:
        raise CookingTimeTooLong(f"cooking time exceeds {limit_minutes} minutes")


def require_kcal_at_most(portion: PortionNutrition, limit_kcal: float | None) -> None:
    """`None` means the kind of recipe has no calorie limit."""
    if limit_kcal is not None and portion.kcal > limit_kcal:
        raise KcalLimitExceeded(f"calories per portion exceed {limit_kcal}")
