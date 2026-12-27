"""Entry point: python -m recipes."""

import uvicorn

from recipes.config import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "recipes.app:create_app",
        factory=True,
        host="0.0.0.0",  # inside a container the server must accept any address
        port=settings.port,
        access_log=False,
        log_config=None,  # logging is configured by structlog; no second setup
    )


if __name__ == "__main__":
    main()
