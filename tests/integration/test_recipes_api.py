"""Behaviour of the recipe creation scenario, recorded before refactoring."""

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.usefixtures("database", "author")

PAYLOAD = {
    "title": "Курица с рисом",
    "kind": "everyday",
    "servings": 2,
    "cooking_time_min": 35,
    "ingredients": [
        {"ingredient_id": "ing-chicken", "amount_g": 200},
        {"ingredient_id": "ing-rice", "amount_g": 150},
    ],
    "steps": [
        {"position": 1, "instruction": "Отварите рис."},
        {"position": 2, "instruction": "Обжарьте курицу."},
    ],
}

FITNESS_PAYLOAD = {
    **PAYLOAD,
    "kind": "fitness",
    "servings": 1,
    "cooking_time_min": 30,
    "ingredients": [
        {"ingredient_id": "ing-chicken", "amount_g": 100},
        {"ingredient_id": "ing-rice", "amount_g": 100},
    ],
}


def test_recipe_is_created(client: TestClient) -> None:
    response = client.post("/api/v1/recipes", json=PAYLOAD)

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Курица с рисом"
    assert body["id"]


def test_created_recipe_can_be_read_back(client: TestClient) -> None:
    created = client.post("/api/v1/recipes", json=PAYLOAD).json()

    response = client.get(f"/api/v1/recipes/{created['id']}")

    assert response.status_code == 200
    assert "created_at" not in response.json()


def test_unknown_recipe_returns_404(client: TestClient) -> None:
    assert client.get("/api/v1/recipes/missing").status_code == 404


@pytest.mark.parametrize(
    ("ingredients", "reason"),
    [
        ([], "empty-composition"),
        (
            [
                {"ingredient_id": "ing-rice", "amount_g": 100},
                {"ingredient_id": "ing-rice", "amount_g": 50},
            ],
            "ingredient-twice",
        ),
        ([{"ingredient_id": "ing-rice", "amount_g": 0}], "zero-amount"),
        ([{"ingredient_id": "ing-unknown", "amount_g": 100}], "unknown-ingredient"),
    ],
    ids=["empty-composition", "ingredient-twice", "zero-amount", "unknown-ingredient"],
)
def test_invalid_composition_is_rejected(
    client: TestClient, ingredients: list[dict[str, object]], reason: str
) -> None:
    response = client.post("/api/v1/recipes", json={**PAYLOAD, "ingredients": ingredients})

    assert response.status_code == 422, reason


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        ({**PAYLOAD, "servings": 0}, "zero-servings"),
        ({**PAYLOAD, "servings": -1}, "negative-servings"),
        ({**PAYLOAD, "cooking_time_min": 0}, "zero-cooking-time"),
        ({**PAYLOAD, "kind": "vegan"}, "unknown-kind"),
        (
            {
                **PAYLOAD,
                "steps": [
                    {"position": 1, "instruction": "Отварите рис."},
                    {"position": 3, "instruction": "Обжарьте курицу."},
                ],
            },
            "gap-in-steps",
        ),
    ],
    ids=["zero-servings", "negative-servings", "zero-cooking-time", "unknown-kind", "gap-in-steps"],
)
def test_invalid_recipe_is_rejected(client: TestClient, payload: dict, reason: str) -> None:
    response = client.post("/api/v1/recipes", json=payload)

    assert response.status_code == 422, reason


def test_everyday_recipe_over_two_hours_is_rejected(client: TestClient) -> None:
    response = client.post("/api/v1/recipes", json={**PAYLOAD, "cooking_time_min": 150})

    assert response.status_code == 422


def test_fitness_recipe_over_500_kcal_is_rejected(client: TestClient) -> None:
    """The fitness limit is the rule that is easy to lose when moving rules around."""
    response = client.post("/api/v1/recipes", json=FITNESS_PAYLOAD)

    assert response.status_code == 201

    heavy = {
        **FITNESS_PAYLOAD,
        "ingredients": [
            {"ingredient_id": "ing-chicken", "amount_g": 200},
            {"ingredient_id": "ing-rice", "amount_g": 150},
        ],
    }
    response = client.post("/api/v1/recipes", json=heavy)

    assert response.status_code == 422
