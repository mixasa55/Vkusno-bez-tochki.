"""Domain objects. No knowledge of HTTP, SQL or frameworks."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import NewType

from recipes.domain.errors import (
    DuplicateIngredient,
    EmptyComposition,
    InvalidAmount,
    InvalidCookingTime,
    InvalidNutrition,
    InvalidServings,
    InvalidStep,
    InvalidStepOrder,
    InvalidTitle,
)

RecipeId = NewType("RecipeId", str)
IngredientId = NewType("IngredientId", str)

# Nutrition values are given per 100 g of an ingredient.
GRAMS_PER_HUNDRED = 100.0


class RecipeKind(StrEnum):
    """Kind of recipe. Limits for each kind live in the strategy table."""

    EVERYDAY = "everyday"
    FITNESS = "fitness"


@dataclass(frozen=True, slots=True)
class Nutrition:
    """Nutrition per 100 g of an ingredient (И-1)."""

    kcal: float
    protein_g: float
    fat_g: float
    carbs_g: float

    def __post_init__(self) -> None:
        values = (self.kcal, self.protein_g, self.fat_g, self.carbs_g)
        if any(value < 0 for value in values):
            raise InvalidNutrition("nutrition values cannot be negative")


@dataclass(frozen=True, slots=True)
class PortionNutrition:
    """Nutrition per serving. Computed from Nutrition and amounts, never stored."""

    kcal: float
    protein_g: float
    fat_g: float
    carbs_g: float


@dataclass(frozen=True, slots=True)
class Servings:
    """Number of servings (И-3)."""

    count: int

    def __post_init__(self) -> None:
        if self.count < 1:
            raise InvalidServings("servings must be a positive integer")


@dataclass(frozen=True, slots=True)
class CookingTime:
    """Cooking time in minutes (И-2)."""

    minutes: int

    def __post_init__(self) -> None:
        if self.minutes <= 0:
            raise InvalidCookingTime("cooking time must be positive")


@dataclass(frozen=True, slots=True)
class RecipeIngredient:
    """Composition item: an ingredient and its amount in grams (И-4)."""

    ingredient_id: IngredientId
    amount_g: float

    def __post_init__(self) -> None:
        if self.amount_g <= 0:
            raise InvalidAmount("amount must be positive")

    def nutrients(self, per_100: Nutrition) -> PortionNutrition:
        """Nutrition of this amount, given the value per 100 g."""
        factor = self.amount_g / GRAMS_PER_HUNDRED
        return PortionNutrition(
            kcal=per_100.kcal * factor,
            protein_g=per_100.protein_g * factor,
            fat_g=per_100.fat_g * factor,
            carbs_g=per_100.carbs_g * factor,
        )


@dataclass(frozen=True, slots=True)
class CookingStep:
    """One instruction step in its order (И-5)."""

    position: int
    instruction: str

    def __post_init__(self) -> None:
        if self.position < 1:
            raise InvalidStepOrder("step position must be positive")
        if not self.instruction.strip():
            raise InvalidStep("step instruction must not be empty")


@dataclass(frozen=True, slots=True)
class RecipeRequest:
    """What a caller asks to create."""

    title: str
    kind: RecipeKind
    servings: Servings
    cooking_time: CookingTime
    ingredients: tuple[RecipeIngredient, ...]
    steps: tuple[CookingStep, ...]


@dataclass(frozen=True, slots=True)
class Recipe:
    """Recipe aggregate root."""

    id: RecipeId
    title: str
    kind: RecipeKind
    servings: Servings
    cooking_time: CookingTime
    ingredients: tuple[RecipeIngredient, ...]
    steps: tuple[CookingStep, ...]
    created_at: datetime

    def __post_init__(self) -> None:
        """Invariants of the aggregate that depend on its own data."""
        if not self.title.strip():
            raise InvalidTitle("title must not be empty")
        if not self.ingredients:
            raise EmptyComposition("recipe must have at least one ingredient")

        ingredient_ids = [item.ingredient_id for item in self.ingredients]
        if len(set(ingredient_ids)) != len(ingredient_ids):
            raise DuplicateIngredient("ingredient is listed twice")

        positions = [step.position for step in self.steps]
        if positions != list(range(1, len(positions) + 1)):
            raise InvalidStepOrder("step positions must start at 1 without gaps")

    def portion_nutrition(
        self, nutrition_by_ingredient: Mapping[IngredientId, Nutrition]
    ) -> PortionNutrition:
        """Nutrition per serving, computed from the catalog values (not stored)."""
        kcal = protein = fat = carbs = 0.0
        for item in self.ingredients:
            nutrients = item.nutrients(nutrition_by_ingredient[item.ingredient_id])
            kcal += nutrients.kcal
            protein += nutrients.protein_g
            fat += nutrients.fat_g
            carbs += nutrients.carbs_g

        servings = self.servings.count
        return PortionNutrition(
            kcal=kcal / servings,
            protein_g=protein / servings,
            fat_g=fat / servings,
            carbs_g=carbs / servings,
        )
