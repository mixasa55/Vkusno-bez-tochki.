import json
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from recipes import worker
from recipes.adapters.cache import RedisPrices
from recipes.adapters.queries import offers
from recipes.domain.events import PricesUpdated


async def test_window():
    client = AsyncMock()
    cache = RedisPrices(client, 3600)
    await cache.write([])
    for seconds in (-60, 0, 45):
        rows = [{"valid_until": datetime.now(UTC) + timedelta(seconds=seconds)}]
        client.mget.return_value = ("2", json.dumps(rows, default=str))
        if seconds <= 0:
            assert await cache.read() is None
            await cache.write(rows)
            client.eval.assert_not_called()
        else:
            db = AsyncMock()
            assert await offers(db, cache)
            db.fetch.assert_not_awaited()
            await cache.write(rows)
            assert 0 < client.eval.await_args.args[-1] <= 45
    await cache.clear()


async def test_cache_unavailable():
    client = AsyncMock()
    client.mget.side_effect = OSError
    client.eval.side_effect = OSError
    db = AsyncMock()
    db.fetch.return_value = [{"valid_until": datetime.now(UTC) + timedelta(minutes=5)}]
    assert await offers(db, RedisPrices(client, 3600)) == db.fetch.return_value


@pytest.mark.parametrize(
    ("cause", "attempt", "target"),
    [
        (OSError(), 1, worker.QUEUE),
        (OSError(), 3, worker.DEAD),
        (ValueError(), 1, worker.DEAD),
        (None, 1, None),
    ],
)
async def test_retry(monkeypatch, cause, attempt, target):
    msg = MagicMock()
    msg.headers = {"attempt": attempt}
    msg.message_id = str(uuid4())
    msg.body = json.dumps(
        {"event_id": msg.message_id, "snapshot_id": str(uuid4()), "kind": worker.KIND}
    ).encode()
    channel = AsyncMock()
    monkeypatch.setattr(worker, "invalidate", AsyncMock(side_effect=cause))
    monkeypatch.setattr(worker.asyncio, "sleep", AsyncMock())
    await worker.consume(msg, channel, None, None, 3)
    publish = channel.default_exchange.publish
    if target:
        assert publish.await_args.kwargs["routing_key"] == target
    else:
        publish.assert_not_awaited()


async def test_publish():
    channel = AsyncMock()
    pub = await worker.topology(channel)
    event = PricesUpdated(uuid4(), uuid4())
    await pub.send(event)
    publish = channel.declare_exchange.return_value.publish
    assert publish.await_args.args[0].message_id == str(event.event_id)
