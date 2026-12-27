"""Application factory."""

import structlog
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from recipes.adapters.db import lifespan
from recipes.api import auth, recipes, search, system
from recipes.api.errors import Problem, handled
from recipes.api.middleware import request_context
from recipes.config import Settings, get_settings
from recipes.domain.errors import DomainError
from recipes.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the application.

    Settings are an argument rather than a global so that tests can
    build the application with a configuration of their own.
    """
    settings = settings or get_settings()
    configure_logging(settings.log_level, settings.environment)

    app = FastAPI(
        lifespan=lifespan,
        title="Recipes API",
        version="1.0.0",
        description="Подбор рецептов и частные черновики авторов",
        docs_url="/docs" if settings.environment == "development" else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.environment == "development" else None,
        responses={
            code: {"model": Problem} for code in (400, 401, 403, 404, 409, 422, 429, 500, 503)
        },
    )
    app.state.settings = settings
    app.state.limit = auth.LoginLimit()
    for error in (RequestValidationError, HTTPException, DomainError):
        app.add_exception_handler(error, handled)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.web_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-Id"],
    )
    app.add_middleware(BaseHTTPMiddleware, dispatch=request_context)
    app.include_router(system.router)
    app.include_router(auth.router)
    app.include_router(search.router)
    app.include_router(recipes.router)
    from recipes.api.contract import enrich

    enrich(app.openapi())

    app.dependency_overrides.setdefault(get_settings, lambda: settings)

    structlog.get_logger().info(
        "service_started",
        version=settings.app_version,
        environment=settings.environment,
        port=settings.port,
    )
    return app
