"""HTTP layer: translates requests into the scenario and errors into status codes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from recipes.api.dependencies import get_recipe_service
from recipes.domain.errors import (
    CookingTimeTooLong,
    DomainError,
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
from recipes.services.recipe_service import RecipeService

router = APIRouter(tags=["recipes"])

_STATUS_BY_ERROR: dict[type[DomainError], int] = {
    InvalidTitle: 422,
    InvalidNutrition: 422,
    InvalidCookingTime: 422,
    InvalidServings: 422,
    InvalidAmount: 422,
    InvalidStepOrder: 422,
    InvalidStep: 422,
    DuplicateIngredient: 422,
    EmptyComposition: 422,
    UnknownIngredient: 422,
    CookingTimeTooLong: 422,
    KcalLimitExceeded: 422,
    RecipeNotFound: 404,
}


class RecipeIngredientModel(BaseModel):
    ingredient_id: str = Field(min_length=1, max_length=64)
    amount_g: float


class RecipeStepModel(BaseModel):
    position: int
    instruction: str = Field(min_length=1)


class CreateRecipeRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    kind: RecipeKind
    servings: int
    cooking_time_min: int
    ingredients: list[RecipeIngredientModel]
    steps: list[RecipeStepModel]


class RecipeResponse(BaseModel):
    id: str
    title: str
    kind: RecipeKind
    servings: int
    cooking_time_min: int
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


def _to_response(recipe: Recipe) -> RecipeResponse:
    return RecipeResponse(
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


@router.post("/api/v1/recipes", status_code=201, response_model=RecipeResponse)
async def create_recipe(
    payload: CreateRecipeRequest,
    service: Annotated[RecipeService, Depends(get_recipe_service)],
) -> RecipeResponse:
    try:
        request = _to_request(payload)
        recipe = service.create(request)
    except tuple(_STATUS_BY_ERROR) as error:
        raise HTTPException(
            status_code=_STATUS_BY_ERROR[type(error)],
            detail=str(error),
        ) from error

    return _to_response(recipe)


@router.get("/api/v1/recipes/{recipe_id}", response_model=RecipeResponse)
async def get_recipe(
    recipe_id: str,
    service: Annotated[RecipeService, Depends(get_recipe_service)],
) -> RecipeResponse:
    try:
        recipe = service.get(RecipeId(recipe_id))
    except RecipeNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    return _to_response(recipe)
