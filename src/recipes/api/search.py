import math
from collections import defaultdict
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

from recipes.adapters.db import Cache, Connection
from recipes.adapters.queries import COMPOSITION, SEARCH, offers
from recipes.api.types import Integer, NutritionLimit
from recipes.domain.models import PortionNutrition, RecipeKind

router = APIRouter(prefix="/api/v1", tags=["search"])
Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=1,
        max_length=40,
        pattern=r"^[а-яёА-ЯЁa-zA-Z][а-яёА-ЯЁa-zA-Z -]*$",
    ),
]


class SearchRequest(BaseModel, extra="forbid"):
    """Калории и белок на порцию. Границы включены. Минимум выше максимума даёт 422."""

    ingredients: list[Name] = Field(
        min_length=1, max_length=3, json_schema_extra={"uniqueItems": True}
    )
    min_kcal: NutritionLimit | None = None
    max_kcal: NutritionLimit | None = None
    min_protein_g: NutritionLimit | None = None
    max_protein_g: NutritionLimit | None = None
    limit: Integer = Field(default=12, ge=1, le=50)
    offset: Integer = Field(default=0, ge=0, le=1000000)

    @model_validator(mode="after")
    def ordered_limits(self) -> SearchRequest:
        for low, high in ((self.min_kcal, self.max_kcal), (self.min_protein_g, self.max_protein_g)):
            if low is not None and high is not None and low > high:
                raise ValueError("Нижняя граница выше верхней")
        return self

    @field_validator("ingredients")
    @classmethod
    def unique(cls, v: list[str]) -> list[str]:
        if len(set(v)) != len(v):
            raise ValueError("Повтор ингредиента")
        return v


class Price(BaseModel):
    value: float
    currency: Literal["RUB"] = "RUB"
    collected_at: datetime
    demonstration: Literal[True] = True


class Offer(Price):
    ingredient_id: str
    store: str
    distance_km: float | None


class Prices(BaseModel):
    items: list[Offer]
    snapshot_collected_at: datetime | None


class MissingIngredient(BaseModel):
    id: str
    name: str
    amount_g: float
    price: Price | None


class Match(BaseModel):
    id: UUID
    title: str
    kind: RecipeKind
    servings: int
    cooking_time_min: int
    match_score: float
    nutrition_per_portion: PortionNutrition | None
    missing_ingredients: list[MissingIngredient]
    prices_available: bool


class Results(BaseModel):
    items: list[Match]
    total: int
    warning: str | None
    suggest_reset_filters: bool


def distance(lat: float, lon: float, a: float, b: float) -> float:
    h = (
        math.sin(math.radians(lat - a) / 2) ** 2
        + math.cos(math.radians(lat))
        * math.cos(math.radians(a))
        * math.sin(math.radians(lon - b) / 2) ** 2
    )
    return 12742 * math.asin(math.sqrt(min(1, h)))


@router.get("/prices")
async def prices(
    cache: Cache,
    conn: Connection,
    ingredients: Annotated[str, Query(min_length=1, max_length=1024)],
    lat: Annotated[
        float | None, Query(ge=-90, le=90, description="Широта. Только вместе с lon.")
    ] = None,
    lon: Annotated[
        float | None, Query(ge=-180, le=180, description="Долгота. Только вместе с lat.")
    ] = None,
) -> Prices:
    if (lat is None) != (lon is None):
        raise HTTPException(422, "Укажите обе координаты")
    ids = set(ingredients.split(","))
    rows = await offers(conn, cache)
    items = []
    for r in rows:
        if r["ingredient_id"] not in ids:
            continue
        d = None
        if lat is not None and lon is not None:
            d = distance(lat, lon, r["latitude"], r["longitude"])
            if d > 2:
                continue
        items.append(
            Offer(
                ingredient_id=r["ingredient_id"],
                store=r["name"],
                distance_km=d,
                value=r["value"],
                collected_at=r["collected_at"],
            )
        )
    items.sort(key=lambda i: i.distance_km or 0)
    return Prices(items=items, snapshot_collected_at=items[0].collected_at if items else None)


@router.post("/recipes/search")
async def search(payload: SearchRequest, conn: Connection, cache: Cache = None) -> Results:
    names = payload.ingredients
    rows = await conn.fetch(
        SEARCH,
        names,
        payload.max_kcal,
        payload.min_protein_g,
        payload.min_kcal,
        payload.max_protein_g,
        payload.limit,
        payload.offset,
    )
    total = rows[0]["total"]
    ids = [r["id"] for r in rows if r["id"]]
    missing: dict[UUID, list[MissingIngredient]] = defaultdict(list)
    if ids:
        prices_by_id: dict[str, Price] = {}
        for offer in await offers(conn, cache):
            prices_by_id.setdefault(offer["ingredient_id"], Price.model_validate(offer))
        for item in await conn.fetch(COMPOSITION, ids):
            if item["name"] not in names:
                missing[item["recipe_id"]].append(
                    MissingIngredient(**dict(item), price=prices_by_id.get(item["id"]))
                )
    items = []
    for r in rows:
        if not r["id"]:
            continue
        nutrition = (
            None
            if r["kcal"] is None
            else PortionNutrition(r["kcal"], r["protein"], r["fat"], r["carbs"])
        )
        parts = missing[r["id"]]
        items.append(
            Match(
                **dict(r),
                match_score=len(names) / r["size"],
                nutrition_per_portion=nutrition,
                missing_ingredients=parts,
                prices_available=all(i.price for i in parts),
            )
        )
    return Results(
        items=items,
        total=total,
        warning="Введите 2–3 продукта для точного поиска"
        if len(names) == 1
        else (None if total else "NO_MATCH"),
        suggest_reset_filters=not total
        and bool(
            payload.min_kcal or payload.max_kcal or payload.min_protein_g or payload.max_protein_g
        ),
    )
