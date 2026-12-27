import json
from datetime import UTC, datetime
from math import degrees

import pytest
import structlog
from pydantic import ValidationError

from recipes.api.search import SearchRequest, distance
from recipes.domain.errors import InvalidStep
from recipes.domain.models import CookingStep
from recipes.logging import configure_logging


@pytest.mark.parametrize("names", [[], ["!!!"], ["рис", "РИС"], ["я" * 41], ["а", "б", "в", "г"]])
def test_bad_names(names):
    with pytest.raises(ValidationError):
        SearchRequest(ingredients=names)


@pytest.mark.parametrize("length", [1, 39, 40])
def test_good_names(length):
    assert SearchRequest(ingredients=["я" * length]).limit == 12


@pytest.mark.parametrize("n", [1.999, 2, 2.001])
def test_radius(n):
    assert distance(0, 0, degrees(n / 6371), 0) == pytest.approx(n)


def test_empty_instruction():
    with pytest.raises(InvalidStep):
        CookingStep(1, "  ")


def test_log(capsys):
    previous = structlog.get_config().copy()
    configure_logging("info", "development")
    structlog.contextvars.bind_contextvars(request_id="case")
    try:
        structlog.get_logger().info("search_done")
        row = json.loads(capsys.readouterr().out)
        assert row["event"] == "search_done" and row["request_id"] == "case"
        assert row["level"] == "info" and datetime.fromisoformat(row["timestamp"]).tzinfo == UTC
    finally:
        structlog.contextvars.clear_contextvars()
        structlog.configure(**previous)


@pytest.mark.parametrize(("minutes", "allowed"), [(44, True), (45, True), (46, False)])
def test_fitness_time(minutes, allowed):
    from recipes.domain.models import RecipeKind
    from recipes.services.policies import policy_for

    assert (minutes <= policy_for(RecipeKind.FITNESS).max_cooking_time_min) == allowed


@pytest.mark.parametrize(
    ("owner", "viewer", "visible"),
    [
        (None, None, True),
        (None, "author", True),
        ("author", None, False),
        ("author", "author", True),
        ("other", "author", False),
        ("other", "other", True),
    ],
)
def test_visibility(owner, viewer, visible):
    from recipes.domain.errors import RecipeNotFound
    from recipes.services.ownership import require_visible

    if visible:
        require_visible(owner, viewer)
    else:
        with pytest.raises(RecipeNotFound):
            require_visible(owner, viewer)


@pytest.mark.parametrize(
    ("one", "filtered", "found"),
    [(True, True, True), (True, False, False), (False, True, False), (False, False, True)],
)
async def test_pairwise_search(one, filtered, found):
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from recipes.api.search import search

    conn = AsyncMock()
    row = dict(
        id=uuid4(),
        total=1,
        title="Рис",
        kind="everyday",
        servings=1,
        cooking_time_min=30,
        size=2,
        kcal=None,
    )
    conn.fetch.side_effect = [[row] if found else [{"id": None, "total": 0}], [], []]
    result = await search(
        SearchRequest(
            ingredients=["рис"] if one else ["рис", "сыр"], max_kcal=500 if filtered else None
        ),
        conn,
    )
    assert bool(result.items) == found
    assert result.suggest_reset_filters == (filtered and not found)
    if found:
        assert result.items[0].nutrition_per_portion is None


def test_token_explicit_claims(settings):
    from recipes.services.auth_service import decode, issue

    key = settings.signing_key.get_secret_value()
    token = issue(key, "a", "reader", "s", "access")
    assert decode(key, token, "access")["sub"] == "a"
