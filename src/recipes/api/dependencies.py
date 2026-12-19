"""Composition root: the single place where implementations are chosen.

It belongs to the delivery layer: it wires FastAPI dependencies,
and domain/ and services/ must not know about the framework.
"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from recipes.adapters.in_memory_repository import InMemoryRecipeRepository
from recipes.adapters.logging_notifier import LoggingNotifier
from recipes.adapters.nutrition_catalog import InMemoryNutritionCatalog
from recipes.adapters.system_clock import SystemClock, UuidIdGenerator
from recipes.config import Settings, get_settings
from recipes.services.policies import policy_for
from recipes.services.recipe_service import RecipeService


@lru_cache
def _repository() -> InMemoryRecipeRepository:
    """Single instance: in-memory storage must survive between requests."""
    return InMemoryRecipeRepository()


@lru_cache
def _catalog() -> InMemoryNutritionCatalog:
    """Single instance: the catalog is read-only and shared by requests."""
    return InMemoryNutritionCatalog()


def get_recipe_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> RecipeService:
    """Build the scenario with the implementations chosen for this process."""
    return RecipeService(
        repository=_repository(),
        catalog=_catalog(),
        clock=SystemClock(),
        ids=UuidIdGenerator(),
        notifier=LoggingNotifier(),
        policy_for=policy_for,
    )
