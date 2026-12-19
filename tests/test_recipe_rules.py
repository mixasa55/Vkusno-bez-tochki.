"""Domain rules and value objects, tested without a server and a database."""

from datetime import UTC, datetime

import pytest

from recipes.domain.errors import (
    CookingTimeTooLong,
    DuplicateIngredient,
    EmptyComposition,
    InvalidAmount,
    InvalidCookingTime,
    InvalidNutrition,
    InvalidServings,
    InvalidStep,
    InvalidStepOrder,
    InvalidTitle,
    KcalLimitExceeded,
    UnknownIngredient,
)
from recipes.domain.models import (
    CookingStep,
    CookingTime,
    IngredientId,
    Nutrition,
    PortionNutrition,
    Recipe,
    RecipeId,
    RecipeIngredient,
    RecipeKind,
    Servings,
)
from recipes.domain.rules import (
    require_cooking_time_at_most,
    require_kcal_at_most,
    require_known_ingredients,
)
from tests.doubles import CHICKEN, EXACT_500, RICE

NOW = datetime(2030, 10, 14, 8, 0, tzinfo=UTC)


def _recipe(**overrides: object) -> Recipe:
    fields: dict[str, object] = {
        "id": RecipeId("r-1"),
        "title": "Курица с рисом",
        "kind": RecipeKind.EVERYDAY,
        "servings": Servings(2),
        "cooking_time": CookingTime(35),
        "ingredients": (
            RecipeIngredient(IngredientId("ing-chicken"), 200),
            RecipeIngredient(IngredientId("ing-rice"), 150),
        ),
        "steps": (CookingStep(1, "Отварите рис."),),
        "created_at": NOW,
    }
    fields.update(overrides)
    return Recipe(**fields)  # type: ignore[arg-type]


@pytest.mark.parametrize("value", [-1.0, -0.001], ids=["negative-kcal", "negative-fraction"])
def test_negative_nutrition_is_rejected(value: float) -> None:
    """И-1: nutrition per 100 g cannot be negative."""
    with pytest.raises(InvalidNutrition):
        Nutrition(kcal=value, protein_g=0, fat_g=0, carbs_g=0)


@pytest.mark.parametrize("minutes", [0, -5], ids=["zero", "negative"])
def test_non_positive_cooking_time_is_rejected(minutes: int) -> None:
    """И-2: cooking time must be positive."""
    with pytest.raises(InvalidCookingTime):
        CookingTime(minutes)


@pytest.mark.parametrize("count", [0, -1], ids=["zero", "negative"])
def test_non_positive_servings_is_rejected(count: int) -> None:
    """И-3: servings is a positive integer."""
    with pytest.raises(InvalidServings):
        Servings(count)


@pytest.mark.parametrize("amount", [0, -10], ids=["zero", "negative"])
def test_non_positive_amount_is_rejected(amount: float) -> None:
    """И-4: amount of an ingredient must be positive."""
    with pytest.raises(InvalidAmount):
        RecipeIngredient(IngredientId("ing-rice"), amount)


def test_duplicate_ingredient_is_rejected() -> None:
    """И-6: the same ingredient cannot be listed twice."""
    with pytest.raises(DuplicateIngredient):
        _recipe(
            ingredients=(
                RecipeIngredient(IngredientId("ing-rice"), 100),
                RecipeIngredient(IngredientId("ing-rice"), 50),
            )
        )


@pytest.mark.parametrize(
    "positions",
    [(1, 3), (1, 1), (2, 3)],
    ids=["gap", "duplicate", "starts-above-one"],
)
def test_broken_step_order_is_rejected(positions: tuple[int, ...]) -> None:
    """И-5: step positions are contiguous and unique."""
    with pytest.raises(InvalidStepOrder):
        _recipe(steps=tuple(CookingStep(position, "Шаг") for position in positions))


def test_step_without_instruction_is_rejected() -> None:
    with pytest.raises(InvalidStep):
        CookingStep(1, "   ")


def test_empty_title_is_rejected() -> None:
    with pytest.raises(InvalidTitle):
        _recipe(title="  ")


def test_empty_composition_is_rejected() -> None:
    with pytest.raises(EmptyComposition):
        _recipe(ingredients=())


def test_portion_nutrition_is_divided_by_servings() -> None:
    """Chicken 200 g + rice 150 g: 525 kcal total, 262.5 per serving."""
    recipe = _recipe()

    portion = recipe.portion_nutrition(
        {IngredientId("ing-chicken"): CHICKEN, IngredientId("ing-rice"): RICE}
    )

    assert portion.kcal == pytest.approx(262.5)
    assert portion.protein_g == pytest.approx(33.025)


def test_cooking_time_at_limit_is_allowed() -> None:
    require_cooking_time_at_most(CookingTime(120), 120)


def test_cooking_time_above_limit_is_rejected() -> None:
    with pytest.raises(CookingTimeTooLong):
        require_cooking_time_at_most(CookingTime(121), 120)


def test_kcal_exactly_at_limit_is_allowed() -> None:
    """AC-04.3: a recipe with exactly 500 kcal stays in the selection."""
    require_kcal_at_most(PortionNutrition(500, 10, 10, 60), 500)


def test_kcal_above_limit_is_rejected() -> None:
    with pytest.raises(KcalLimitExceeded):
        require_kcal_at_most(PortionNutrition(500.5, 10, 10, 60), 500)


def test_no_kcal_limit_accepts_any_value() -> None:
    require_kcal_at_most(PortionNutrition(5000, 10, 10, 60), None)


def test_unknown_ingredient_is_rejected() -> None:
    ingredients = (RecipeIngredient(IngredientId("ing-unknown"), 100),)

    with pytest.raises(UnknownIngredient):
        require_known_ingredients(ingredients, lambda ingredient_id: False)


def test_known_ingredient_is_accepted() -> None:
    ingredients = (RecipeIngredient(IngredientId("ing-chicken"), 100),)

    require_known_ingredients(ingredients, lambda ingredient_id: ingredient_id == "ing-chicken")


def test_exact_500_nutrition_stays_within_the_limit() -> None:
    """The catalog value itself is not rounded: 100 g of EXACT_500 is 500 kcal."""
    portion = RecipeIngredient(IngredientId("ing-exact"), 100).nutrients(EXACT_500)

    require_kcal_at_most(portion, 500)
