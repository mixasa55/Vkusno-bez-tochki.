"""Publish committed price changes, then invalidate the read cache."""

import asyncio
import json
import random
import signal
from datetime import UTC, datetime
from functools import partial
from typing import Any
from uuid import UUID

import aio_pika as mq
import asyncpg
import structlog
from aio_pika.abc import AbstractChannel, AbstractExchange, AbstractIncomingMessage
from redis.exceptions import RedisError

from recipes.adapters.cache import RedisPrices, connect
from recipes.adapters.outbox import invalidate, relay
from recipes.config import Settings, get_settings
from recipes.domain.events import PricesUpdated
from recipes.logging import configure_logging
from recipes.ports.cache import PriceCache

QUEUE = "prices.invalidate"
DEAD = QUEUE + ".dead"
KIND = "prices.updated"


class Publisher:
    def __init__(self, exchange: AbstractExchange) -> None:
        self.exchange = exchange

    async def send(self, event: PricesUpdated) -> None:
        body = json.dumps(
            {
                "event_id": str(event.event_id),
                "snapshot_id": str(event.snapshot_id),
                "kind": event.kind,
            }
        ).encode()
        await self.exchange.publish(
            mq.Message(
                body, delivery_mode=mq.DeliveryMode.PERSISTENT, message_id=str(event.event_id)
            ),
            routing_key=event.kind,
            mandatory=True,
            timeout=3,
        )


async def topology(channel: AbstractChannel) -> Publisher:
    exchange = await channel.declare_exchange("recipes", mq.ExchangeType.TOPIC, durable=True)
    queue = await channel.declare_queue(QUEUE, durable=True)
    await queue.bind(exchange, KIND)
    await channel.declare_queue(DEAD, durable=True)
    await channel.set_qos(prefetch_count=4)
    return Publisher(exchange)


async def consume(
    msg: AbstractIncomingMessage,
    channel: AbstractChannel,
    pool: asyncpg.Pool,
    cache: PriceCache,
    limit: int,
) -> None:
    logger = structlog.get_logger()
    async with msg.process(requeue=True):
        raw = msg.headers.get("attempt")
        attempt = raw if isinstance(raw, int) and raw > 0 else 1
        try:
            body = json.loads(msg.body)
            if body["kind"] != KIND:
                return
            event = PricesUpdated(UUID(body["event_id"]), UUID(body["snapshot_id"]))
            logger.info("event_received", event_id=str(event.event_id))
            done = await invalidate(pool, cache, event)
            logger.info(
                "event_processed" if done else "event_duplicate", event_id=str(event.event_id)
            )
        except Exception as exc:
            transient = isinstance(exc, (OSError, TimeoutError, RedisError, asyncpg.PostgresError))
            retry = transient and attempt < limit
            if retry:
                await asyncio.sleep(random.uniform(0.2, 0.4) * 2 ** (attempt - 1))
            headers: dict[str, Any] = {
                "attempt": attempt + 1 if retry else attempt,
                "kind": KIND,
                "reason": type(exc).__name__,
                "at": datetime.now(UTC).isoformat(),
            }
            await channel.default_exchange.publish(
                mq.Message(
                    msg.body,
                    headers=headers,
                    delivery_mode=mq.DeliveryMode.PERSISTENT,
                    message_id=msg.message_id,
                ),
                routing_key=QUEUE if retry else DEAD,
                timeout=3,
            )
            logger.warning(
                "event_retry" if retry else "event_dead", attempt=attempt, event_id=msg.message_id
            )


async def serve(settings: Settings, stop: asyncio.Event) -> None:
    if not settings.broker_url or not settings.cache_url:
        raise ValueError("Worker requires BROKER_URL and CACHE_URL")
    client = connect(settings.cache_url)
    try:
        async with asyncpg.create_pool(
            str(settings.database_url), min_size=0, max_size=5, timeout=3, command_timeout=3
        ) as pool:
            while not stop.is_set():
                try:
                    async with await mq.connect(settings.broker_url, timeout=3) as connection:
                        channel = await connection.channel(
                            publisher_confirms=True, on_return_raises=True
                        )
                        bus = await topology(channel)
                        queue = await channel.get_queue(QUEUE)
                        cache = RedisPrices(client, settings.cache_ttl)

                        tag = await queue.consume(
                            partial(
                                consume,
                                channel=channel,
                                pool=pool,
                                cache=cache,
                                limit=settings.attempts,
                            )
                        )
                        while not stop.is_set() and not connection.is_closed:
                            if not await relay(pool, bus):
                                await asyncio.sleep(0.25)
                        if not connection.is_closed:
                            await queue.cancel(tag)
                except Exception as exc:
                    structlog.get_logger().warning("event_unavailable", reason=type(exc).__name__)
                    await asyncio.sleep(2)
    finally:
        await client.aclose()


async def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level, settings.environment)
    stop = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(sig, stop.set)
    await serve(settings, stop)


if __name__ == "__main__":
    asyncio.run(main())
