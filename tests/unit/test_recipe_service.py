"""The scenario, tested without a server and without a database."""

from datetime import UTC, datetime

import pytest

from recipes.adapters.in_memory_repository import InMemoryRecipeRepository
from recipes.domain.errors import (
    CookingTimeTooLong,
    KcalLimitExceeded,
    RecipeNotFound,
    UnknownIngredient,
)
from recipes.domain.models import (
    CookingStep,
    CookingTime,
    IngredientId,
    Recipe,
    RecipeId,
    RecipeIngredient,
    RecipeKind,
    RecipeRequest,
    Servings,
)
from recipes.services.policies import policy_for
from recipes.services.recipe_service import RecipeService
from tests.doubles import (
    CHICKEN,
    EXACT_500,
    RICE,
    FixedCatalog,
    FixedClock,
    SequentialIds,
    SpyNotifier,
)

NOW = datetime(2030, 10, 14, 8, 0, tzinfo=UTC)

CATALOG = FixedCatalog(
    {
        IngredientId("ing-chicken"): CHICKEN,
        IngredientId("ing-rice"): RICE,
        IngredientId("ing-exact"): EXACT_500,
    }
)


def _request(
    *,
    kind: RecipeKind = RecipeKind.EVERYDAY,
    cooking_time_min: int = 35,
    servings: int = 2,
    ingredients: tuple[RecipeIngredient, ...] | None = None,
) -> RecipeRequest:
    return RecipeRequest(
        title="Курица с рисом",
        kind=kind,
        servings=Servings(servings),
        cooking_time=CookingTime(cooking_time_min),
        ingredients=ingredients
        or (
            RecipeIngredient(IngredientId("ing-chicken"), 200),
            RecipeIngredient(IngredientId("ing-rice"), 150),
        ),
        steps=(CookingStep(1, "Отварите рис."),),
    )


@pytest.fixture
def service() -> tuple[RecipeService, SpyNotifier]:
    notifier = SpyNotifier()
    return (
        RecipeService(
            repository=InMemoryRecipeRepository(),
            catalog=CATALOG,
            clock=FixedClock(NOW),
            ids=SequentialIds(),
            notifier=notifier,
            policy_for=policy_for,
        ),
        notifier,
    )


async def test_recipe_gets_a_generated_id(service: tuple[RecipeService, SpyNotifier]) -> None:
    recipe_service, _ = service

    recipe = await recipe_service.create(_request())

    assert recipe.id == "r-1"


async def test_second_recipe_gets_the_next_id(service: tuple[RecipeService, SpyNotifier]) -> None:
    recipe_service, _ = service
    await recipe_service.create(_request())

    recipe = await recipe_service.create(_request())

    assert recipe.id == "r-2"


async def test_recipe_is_saved_with_the_clock_time(
    service: tuple[RecipeService, SpyNotifier],
) -> None:
    recipe_service, _ = service

    recipe = await recipe_service.create(_request())

    assert recipe.created_at == NOW
    assert (await recipe_service.get(recipe.id)).title == "Курица с рисом"


async def test_unknown_recipe_raises(service: tuple[RecipeService, SpyNotifier]) -> None:
    recipe_service, _ = service

    with pytest.raises(RecipeNotFound):
        await recipe_service.get(RecipeId("missing"))


async def test_unknown_ingredient_is_rejected(service: tuple[RecipeService, SpyNotifier]) -> None:
    recipe_service, _ = service
    request = _request(ingredients=(RecipeIngredient(IngredientId("ing-unknown"), 100),))

    with pytest.raises(UnknownIngredient):
        await recipe_service.create(request)


async def test_recipe_is_notified(service: tuple[RecipeService, SpyNotifier]) -> None:
    """Spy in use: the outgoing action is the requirement itself."""
    recipe_service, notifier = service

    recipe = await recipe_service.create(_request())

    assert notifier.notified == [(recipe.id, "Курица с рисом")]


async def test_rejected_recipe_does_not_notify(service: tuple[RecipeService, SpyNotifier]) -> None:
    recipe_service, notifier = service

    with pytest.raises(CookingTimeTooLong):
        await recipe_service.create(_request(cooking_time_min=500))

    assert notifier.notified == []


async def test_everyday_recipe_has_no_calorie_limit(
    service: tuple[RecipeService, SpyNotifier],
) -> None:
    """Only the fitness kind limits calories; behaviour of the everyday kind is unchanged."""
    recipe_service, _ = service
    request = _request(ingredients=(RecipeIngredient(IngredientId("ing-exact"), 1000),))

    recipe = await recipe_service.create(request)

    assert recipe.id == "r-1"


@pytest.mark.parametrize(
    ("kind", "cooking_time_min", "rejected"),
    [
        (RecipeKind.EVERYDAY, 60, False),
        (RecipeKind.FITNESS, 60, True),
    ],
    ids=["everyday", "fitness"],
)
async def test_fitness_recipe_has_its_own_time_limit(
    kind: RecipeKind,
    cooking_time_min: int,
    rejected: bool,
) -> None:
    """Strategy in use: the same request gets two different outcomes by kind."""
    recipe_service = RecipeService(
        repository=InMemoryRecipeRepository(),
        catalog=CATALOG,
        clock=FixedClock(NOW),
        ids=SequentialIds(),
        notifier=SpyNotifier(),
        policy_for=policy_for,
    )
    request = _request(kind=kind, cooking_time_min=cooking_time_min)

    if rejected:
        with pytest.raises(CookingTimeTooLong):
            await recipe_service.create(request)
    else:
        assert (await recipe_service.create(request)).id == "r-1"


@pytest.mark.parametrize(
    ("amount_g", "rejected"),
    [(100, False), (101, True)],
    ids=["at-limit-500-kcal", "above-limit-505-kcal"],
)
async def test_fitness_recipe_kcal_boundary(amount_g: float, rejected: bool) -> None:
    """The rule that is easy to lose when moving rules around (AC-04.3)."""
    recipe_service = RecipeService(
        repository=InMemoryRecipeRepository(),
        catalog=CATALOG,
        clock=FixedClock(NOW),
        ids=SequentialIds(),
        notifier=SpyNotifier(),
        policy_for=policy_for,
    )
    request = _request(
        kind=RecipeKind.FITNESS,
        cooking_time_min=30,
        servings=1,
        ingredients=(RecipeIngredient(IngredientId("ing-exact"), amount_g),),
    )

    if rejected:
        with pytest.raises(KcalLimitExceeded):
            await recipe_service.create(request)
    else:
        recipe: Recipe = await recipe_service.create(request)
        assert recipe.kind is RecipeKind.FITNESS
