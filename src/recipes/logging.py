"""Structured logging setup."""

import json
import logging
import sys
from datetime import UTC, datetime

import structlog

from recipes.config import Environment, LogLevel

_LEVELS: dict[LogLevel, int] = {
    "debug": logging.DEBUG,
    "info": logging.INFO,
    "warning": logging.WARNING,
    "error": logging.ERROR,
}


class LibraryFormatter(logging.Formatter):
    """Keep library messages in the same envelope without request bodies or URLs."""

    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "level": record.levelname.lower(),
                "event": record.name,
                "request_id": structlog.contextvars.get_contextvars().get("request_id", "system"),
                "source": record.funcName,
            }
        )


def configure_logging(level: LogLevel, environment: Environment) -> None:
    """Configure structlog for the whole process."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(LibraryFormatter())
    logging.basicConfig(handlers=[handler], level=_LEVELS[level])

    processors: list[structlog.typing.Processor] = [
        structlog.contextvars.merge_contextvars,
        lambda _logger, _name, event: {"request_id": "system", **event},
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    processors.append(structlog.processors.JSONRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(_LEVELS[level]),
        logger_factory=structlog.PrintLoggerFactory(sys.stdout),
        cache_logger_on_first_use=True,
    )
