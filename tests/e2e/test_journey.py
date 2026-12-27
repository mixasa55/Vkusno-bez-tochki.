import pytest

from recipes.api.contract import RID

pytestmark = pytest.mark.usefixtures("database")
SEARCH = "/api/v1/recipes/search"


@pytest.mark.parametrize(
    ("names", "kcal", "protein", "expected"),
    [
        (["курица", "рис"], None, None, True),
        (["курица", "рис"], 342, 30, True),
        (["курица", "рис"], 341, None, False),
        (["курица", "рис"], 500, 100, False),
        (["курица"], None, 30, True),
        (["сыр", "рис"], None, None, False),
        (["курица", "рис", "помидоры"], 500, None, True),
    ],
)
def test_decisions(client, names, kcal, protein, expected):
    data = client.post(
        SEARCH, json={"ingredients": names, "max_kcal": kcal, "min_protein_g": protein}
    ).json()
    assert any(item["id"] == RID for item in data["items"]) == expected
    if len(names) == 1:
        assert data["warning"] == "Введите 2–3 продукта для точного поиска"
    if protein == 100:
        assert data["suggest_reset_filters"]


@pytest.mark.parametrize("value", [-1, 0, "500", True])
def test_invalid_filter(client, value):
    res = client.post(SEARCH, json={"ingredients": ["рис"], "max_kcal": value})
    assert res.status_code == 422 and res.json()["fields"] == ["body.max_kcal"]


def test_search_then_read(client):
    data = client.post(SEARCH, json={"ingredients": ["курица", "рис"], "limit": 1}).json()
    assert len(data["items"]) == 1 and data["total"] >= 2
    path = "/api/v1/recipes/" + data["items"][0]["id"]
    recipe = client.get(path).json()
    assert recipe["steps"] == client.get(path + "/steps").json()["steps"]
    assert client.get("/api/v1/prices?ingredients=ing-rice&lat=55").status_code == 422


def test_ranges_before_pagination(client):
    query = {
        "ingredients": ["курица", "рис"],
        "min_kcal": 341,
        "max_kcal": 342,
        "min_protein_g": 40,
        "max_protein_g": 41,
        "limit": 1,
    }
    data = client.post(SEARCH, json=query).json()
    assert data["total"] == 1 and data["items"][0]["id"] == RID
    for extra in ({"min_kcal": 342}, {"max_protein_g": 40}):
        empty = client.post(SEARCH, json={**query, **extra}).json()
        assert empty["total"] == 0 and empty["suggest_reset_filters"]
    for extra in ({"min_kcal": 343}, {"max_protein_g": 39}):
        assert client.post(SEARCH, json={**query, **extra}).status_code == 422
