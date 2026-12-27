"""Request-scoped logging context."""

import time
import uuid
from collections.abc import Awaitable, Callable

import asyncpg
import structlog
from fastapi import Request, Response

from recipes.api.errors import problem

REQUEST_ID_HEADER = "X-Request-Id"


async def request_context(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Bind a request id to the logging context and log the outcome."""
    request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
    request.state.request_id = request_id  # for handlers and error responses

    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id=request_id,
        method=request.method,
        path=request.url.path,
    )

    logger = structlog.get_logger()
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except asyncpg.PostgresError, OSError, TimeoutError:
        response = problem(request, 503, "Сервис временно недоступен")
    except Exception:
        logger.error("request_failed", duration_ms=_elapsed_ms(started))
        response = problem(request, 500, "Внутренняя ошибка")

    logger.info(
        "request_handled",
        status_code=response.status_code,
        duration_ms=_elapsed_ms(started),
    )
    response.headers[REQUEST_ID_HEADER] = request_id
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
            "Permissions-Policy": "geolocation=(self)",
        }
    )
    if request.app.state.settings.environment == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
        response.headers["Content-Security-Policy"] = "default-src 'none'"
    return response


def _elapsed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)
