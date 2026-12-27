"""One row lock per delivery. PostgreSQL rollback releases unfinished claims."""

import asyncpg
import structlog

from recipes.domain.events import PricesUpdated
from recipes.ports.cache import EventBus, PriceCache


async def relay(pool: asyncpg.Pool, bus: EventBus) -> bool:
    async with pool.acquire(timeout=3) as db, db.transaction():
        row = await db.fetchrow("""SELECT * FROM outbox WHERE sent_at IS NULL
            ORDER BY created_at LIMIT 1 FOR UPDATE SKIP LOCKED""")
        if not row:
            return False
        await bus.send(PricesUpdated(row["id"], row["snapshot_id"]))
        await db.execute("UPDATE outbox SET sent_at=now() WHERE id=$1", row["id"])
    structlog.get_logger().info("event_published", event_id=str(row["id"]))
    return True


async def invalidate(pool: asyncpg.Pool, cache: PriceCache, event: PricesUpdated) -> bool:
    async with pool.acquire(timeout=3) as db, db.transaction():
        claimed = await db.fetchval(
            """INSERT INTO processed_event(id) VALUES($1)
            ON CONFLICT DO NOTHING RETURNING id""",
            event.event_id,
        )
        if not claimed:
            return False
        await cache.clear()
    return True
