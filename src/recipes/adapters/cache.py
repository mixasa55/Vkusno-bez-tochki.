import json
from datetime import UTC, datetime

import structlog
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError

KEY = "recipes:prices:v1"


def connect(url: str) -> Redis:
    return Redis.from_url(
        url,
        socket_connect_timeout=0.15,
        socket_timeout=0.15,
        retry=Retry(NoBackoff(), 0),
        decode_responses=True,
    )


class RedisPrices:
    """One instance per request. Reject stale fills after concurrent invalidation."""

    def __init__(self, client: Redis, ttl: int) -> None:
        self.client = client
        self.ttl = ttl
        self.epoch: bytes | str | None = None

    async def read(self) -> list[dict] | None:
        try:
            self.epoch, raw = await self.client.mget(KEY + ":epoch", KEY)
            if raw:
                rows: list[dict] = json.loads(raw)
                if rows and datetime.fromisoformat(rows[0]["valid_until"]) > datetime.now(UTC):
                    structlog.get_logger().info("cache_hit")
                    return rows
        except RedisError, OSError, ValueError, TypeError, KeyError:
            structlog.get_logger().warning("cache_miss")
        return None

    async def write(self, rows: list[dict]) -> None:
        if not rows:
            return
        ttl = min(self.ttl, int((rows[0]["valid_until"] - datetime.now(UTC)).total_seconds()))
        if ttl > 0:
            try:
                await self.client.eval(
                    """
                    if (redis.call('get',KEYS[2]) or '')==ARGV[1] then
                        return redis.call('set',KEYS[1],ARGV[2],'EX',ARGV[3])
                    end
                    return 0""",
                    2,
                    KEY,
                    KEY + ":epoch",
                    self.epoch or "",
                    json.dumps(rows, default=str),
                    ttl,
                )
            except RedisError, OSError:
                structlog.get_logger().warning("cache_write_failed")

    async def clear(self) -> None:
        await self.client.eval(
            "redis.call('incr',KEYS[2]); return redis.call('del',KEYS[1])", 2, KEY, KEY + ":epoch"
        )
