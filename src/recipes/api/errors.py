from http import HTTPStatus

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from recipes.domain.errors import DomainError, RecipeConflict, RecipeNotFound


class Problem(BaseModel):
    type: str
    title: str
    status: int
    detail: str
    instance: str
    request_id: str
    fields: list[str]


def problem(
    request: Request,
    status: int,
    detail: str = "",
    fields: list[str] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    title = HTTPStatus(status).phrase
    body = Problem(
        type=f"urn:recipes:error:{status}",
        title=title,
        status=status,
        detail=detail or title,
        instance=request.url.path,
        request_id=request.state.request_id,
        fields=fields or [],
    )
    return JSONResponse(
        body.model_dump(),
        status_code=status,
        media_type="application/problem+json",
        headers={"WWW-Authenticate": "Bearer"} if status == 401 else headers,
    )


async def handled(request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, RequestValidationError):
        return problem(
            request,
            422,
            "Проверьте поля ввода",
            [".".join(map(str, e["loc"])) for e in exc.errors()],
        )
    if isinstance(exc, HTTPException):
        return problem(request, exc.status_code, str(exc.detail), headers=dict(exc.headers or {}))
    if isinstance(exc, DomainError):
        code = {RecipeConflict: 409, RecipeNotFound: 404}.get(type(exc), 422)
        return problem(request, code, str(exc))
    return problem(request, 500)
