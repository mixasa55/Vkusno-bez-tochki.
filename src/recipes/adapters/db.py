from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import asyncpg
from fastapi import Depends, FastAPI, Request

from recipes.adapters.cache import RedisPrices, connect
from recipes.ports.cache import PriceCache


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with asyncpg.create_pool(
        str(app.state.settings.database_url), min_size=0, max_size=10, timeout=3, command_timeout=3
    ) as pool:
        app.state.pool = pool
        url = app.state.settings.cache_url
        app.state.cache = connect(url) if url else None
        try:
            yield
        finally:
            if app.state.cache:
                await app.state.cache.aclose()


async def transaction(request: Request) -> AsyncIterator[asyncpg.Connection]:
    async with request.app.state.pool.acquire(timeout=4) as conn, conn.transaction():
        yield conn


Connection = Annotated[asyncpg.Connection, Depends(transaction, scope="function")]


def price_cache(request: Request) -> PriceCache | None:
    client = request.app.state.cache
    return RedisPrices(client, request.app.state.settings.cache_ttl) if client else None


Cache = Annotated[PriceCache | None, Depends(price_cache)]
