"""System endpoints: liveness and version."""

from typing import Annotated, Literal

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from recipes.config import Settings, get_settings

router = APIRouter(tags=["system"])


class HealthResponse(BaseModel):
    """Liveness answer. Deliberately free of external dependencies."""

    status: Literal["ok"] = "ok"


class VersionResponse(BaseModel):
    """Version of the running code."""

    version: str = Field(examples=["1.2.3"])
    environment: str = Field(examples=["production"])


@router.get(
    "/health", response_model=HealthResponse, include_in_schema=False, summary="Liveness probe"
)
async def health() -> HealthResponse:
    """Report that the process is alive.

    This handler must not touch the database, the cache or any other
    external system: a liveness probe that fails because a dependency
    is down causes the orchestrator to restart healthy processes.
    """
    return HealthResponse()


@router.get(
    "/version", response_model=VersionResponse, include_in_schema=False, summary="Running version"
)
async def version(
    settings: Annotated[Settings, Depends(get_settings)],
) -> VersionResponse:
    """Report the version and the environment of the running code."""
    return VersionResponse(version=settings.app_version, environment=settings.environment)


@router.get("/api/v1/health")
async def ready(request: Request) -> HealthResponse:
    try:
        async with request.app.state.pool.acquire(timeout=2) as conn:
            await conn.fetchval("SELECT id FROM recipe LIMIT 1")
    except (OSError, TimeoutError, asyncpg.PostgresError) as exc:
        raise HTTPException(503, "База недоступна") from exc
    return HealthResponse()
