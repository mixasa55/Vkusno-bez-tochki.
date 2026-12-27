from recipes.adapters.db import Connection
from recipes.adapters.logging_notifier import LoggingNotifier
from recipes.adapters.nutrition_catalog import InMemoryNutritionCatalog
from recipes.adapters.postgres_recipe_repository import PostgresRecipeRepository, catalog
from recipes.adapters.system_clock import SystemClock, UuidIdGenerator
from recipes.api.auth import Viewer
from recipes.services.policies import policy_for
from recipes.services.recipe_service import RecipeService


async def get_recipe_service(conn: Connection, viewer: Viewer) -> RecipeService:
    return RecipeService(
        PostgresRecipeRepository(conn, viewer),
        InMemoryNutritionCatalog(await catalog(conn)),
        SystemClock(),
        UuidIdGenerator(),
        LoggingNotifier(),
        policy_for,
    )
