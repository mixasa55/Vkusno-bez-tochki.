"""HTTP layer: translates requests into the scenario and errors into status codes."""

import hashlib
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field

from recipes.adapters.db import Connection
from recipes.adapters.postgres_recipe_repository import catalog
from recipes.api.auth import Viewer
from recipes.api.dependencies import get_recipe_service
from recipes.api.types import Integer
from recipes.domain.models import (
    CookingStep,
    CookingTime,
    IngredientId,
    PortionNutrition,
    Recipe,
    RecipeId,
    RecipeIngredient,
    RecipeKind,
    RecipeRequest,
    Servings,
)
from recipes.services.recipe_service import RecipeService

router = APIRouter(tags=["recipes"])


class RecipeIngredientModel(BaseModel, extra="forbid"):
    ingredient_id: str = Field(min_length=1, max_length=64)
    amount_g: float = Field(gt=0, le=1000000, strict=True)


class RecipeStepModel(BaseModel, extra="forbid"):
    position: Integer = Field(ge=1, le=500)
    instruction: str = Field(min_length=1, pattern=r"\S")


class CreateRecipeRequest(BaseModel, extra="forbid"):
    title: str = Field(min_length=1, max_length=200, pattern=r"\S", description="Непустое название")
    kind: RecipeKind
    servings: Integer = Field(ge=1, le=10000)
    cooking_time_min: Integer = Field(ge=1, le=120)
    ingredients: list[RecipeIngredientModel] = Field(
        min_length=1, description="Идентификаторы из каталога, без повторов"
    )
    steps: list[RecipeStepModel] = Field(
        max_length=500, description="Шаги с позициями от 1 без пропусков"
    )


class RecipeResponse(BaseModel):
    nutrition_per_portion: PortionNutrition | None
    ingredient_names: dict[str, str]
    id: str
    title: str
    kind: RecipeKind
    servings: Integer = Field(ge=1, le=10000)
    cooking_time_min: Integer = Field(ge=1, le=120)
    ingredients: list[RecipeIngredientModel]
    steps: list[RecipeStepModel]


def _to_request(payload: CreateRecipeRequest) -> RecipeRequest:
    """Translate the HTTP body into domain objects. May raise a domain error."""
    return RecipeRequest(
        title=payload.title,
        kind=payload.kind,
        servings=Servings(payload.servings),
        cooking_time=CookingTime(payload.cooking_time_min),
        ingredients=tuple(
            RecipeIngredient(
                ingredient_id=IngredientId(item.ingredient_id),
                amount_g=item.amount_g,
            )
            for item in payload.ingredients
        ),
        steps=tuple(
            CookingStep(position=step.position, instruction=step.instruction)
            for step in payload.steps
        ),
    )


async def _to_response(recipe: Recipe, conn: Connection) -> RecipeResponse:
    nutrients = await catalog(conn)
    names = await conn.fetch(
        "SELECT id,name FROM ingredient WHERE id=ANY($1::text[])",
        [i.ingredient_id for i in recipe.ingredients],
    )
    return RecipeResponse(
        ingredient_names={i["id"]: i["name"] for i in names},
        nutrition_per_portion=recipe.portion_nutrition(nutrients)
        if all(i.ingredient_id in nutrients for i in recipe.ingredients)
        else None,
        id=recipe.id,
        title=recipe.title,
        kind=recipe.kind,
        servings=recipe.servings.count,
        cooking_time_min=recipe.cooking_time.minutes,
        ingredients=[
            RecipeIngredientModel(ingredient_id=item.ingredient_id, amount_g=item.amount_g)
            for item in recipe.ingredients
        ],
        steps=[
            RecipeStepModel(position=step.position, instruction=step.instruction)
            for step in recipe.steps
        ],
    )


Service = Annotated[RecipeService, Depends(get_recipe_service, scope="function")]


@router.post(
    "/api/v1/recipes",
    status_code=201,
    responses={
        201: {
            "headers": {
                "Location": {"schema": {"type": "string"}, "description": "Адрес черновика"}
            }
        }
    },
)
async def create_recipe(
    payload: CreateRecipeRequest,
    request: Request,
    response: Response,
    service: Service,
    conn: Connection,
    viewer: Viewer,
    idempotency_key: Annotated[UUID | None, Header()] = None,
) -> RecipeResponse:
    if not viewer:
        raise HTTPException(401)
    if request.state.role != "author":
        raise HTTPException(403)
    if not idempotency_key:
        raise HTTPException(422, "Нужен Idempotency-Key")
    fingerprint = hashlib.sha256(payload.model_dump_json().encode()).hexdigest()
    await conn.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended($1,0))", viewer + str(idempotency_key)
    )
    saved = await conn.fetchrow(
        """SELECT * FROM submission
        WHERE owner_id=$1 AND key=$2 AND expires_at>now()""",
        viewer,
        idempotency_key,
    )
    if saved:
        if saved["fingerprint"] != fingerprint:
            raise HTTPException(422, "Ключ уже использован для другого запроса")
        result = RecipeResponse.model_validate_json(saved["response"])
    else:
        recipe = await service.create(_to_request(payload))
        await conn.execute("UPDATE recipe SET owner_id=$1 WHERE id=$2", viewer, recipe.id)
        result = await _to_response(recipe, conn)
        await conn.execute(
            """INSERT INTO submission(owner_id,key,fingerprint,response)
            VALUES($1,$2,$3,$4) ON CONFLICT(owner_id,key) DO UPDATE SET
            fingerprint=excluded.fingerprint,response=excluded.response,
            expires_at=excluded.expires_at""",
            viewer,
            idempotency_key,
            fingerprint,
            result.model_dump_json(),
        )
    response.headers["Location"] = "/api/v1/recipes/" + result.id
    return result


@router.get("/api/v1/recipes/{recipe_id}")
async def get_recipe(recipe_id: str, service: Service, conn: Connection) -> RecipeResponse:
    return await _to_response(await service.get(RecipeId(recipe_id)), conn)


class Steps(BaseModel):
    recipe_id: str
    steps: list[RecipeStepModel]
    warning: str | None


@router.get("/api/v1/recipes/{recipe_id}/steps")
async def steps(recipe_id: str, service: Service) -> Steps:
    recipe = await service.get(RecipeId(recipe_id))
    return Steps(
        recipe_id=recipe.id,
        steps=[
            RecipeStepModel(position=s.position, instruction=s.instruction) for s in recipe.steps
        ],
        warning=None if recipe.steps else "INSTRUCTION_EMPTY",
    )
