"""Use dedicated TEST_BROKER_URL and TEST_CACHE_URL only."""

import asyncio
import os
from unittest.mock import AsyncMock
from uuid import uuid4

import asyncpg
import pytest

from recipes.adapters.cache import KEY, RedisPrices, connect
from recipes.adapters.outbox import invalidate
from recipes.domain.events import PricesUpdated
from recipes.worker import serve


async def test_retry_claim(database):
    event = PricesUpdated(uuid4(), uuid4())
    cache = AsyncMock()
    async with asyncpg.create_pool(database, min_size=1) as pool:
        cache.clear.side_effect = OSError
        with pytest.raises(OSError):
            await invalidate(pool, cache, event)
        cache.clear.side_effect = None
        assert await invalidate(pool, cache, event)
        assert not await invalidate(pool, cache, event)
        assert await invalidate(pool, cache, PricesUpdated(uuid4(), uuid4()))
        assert cache.clear.await_count == 3


async def test_event_flow(database, settings):
    settings.cache_url = os.getenv("TEST_CACHE_URL")
    settings.broker_url = os.getenv("TEST_BROKER_URL")
    if not settings.cache_url or not settings.broker_url:
        pytest.skip("dedicated broker and cache required")
    client = connect(settings.cache_url)
    stop = asyncio.Event()
    job = asyncio.create_task(serve(settings, stop))
    db = await asyncpg.connect(database)
    try:
        async with asyncio.timeout(18):
            while await db.fetchval("SELECT 1 FROM outbox WHERE sent_at IS NULL"):
                await asyncio.sleep(0.1)
            await client.set(KEY, "old", ex=30)
            snapshot = await db.fetchval("""INSERT INTO price_snapshot
                (collected_at,valid_until,source_status)
                VALUES(now(),now()+interval '1 hour','failed') RETURNING id""")
            while not await db.fetchval(
                """SELECT 1 FROM outbox JOIN processed_event USING(id)
                WHERE snapshot_id=$1 AND sent_at IS NOT NULL""",
                snapshot,
            ):
                await asyncio.sleep(0.1)
            assert await client.get(KEY) is None
            assert await RedisPrices(client, 60).read() is None
    finally:
        stop.set()
        await job
        await client.aclose()
        await db.close()
