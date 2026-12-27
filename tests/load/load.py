"""Measure open-loop search traffic. Use a disposable recipes_load database."""

import asyncio
import math
import os
import time

import httpx
import psycopg


async def run(size, rate, duration=30):
    async with httpx.AsyncClient(
        base_url=os.getenv("BASE_URL", "http://127.0.0.1:18129"), timeout=5
    ) as client:
        samples = []
        errors = 0

        async def hit():
            nonlocal errors
            start = time.perf_counter()
            try:
                res = await client.post(
                    "/api/v1/recipes/search", json={"ingredients": ["курица", "рис"]}
                )
                if res.status_code != 200 or res.json()["total"] != size - 1:
                    errors += 1
            except httpx.HTTPError:
                errors += 1
            samples.append(1000 * (time.perf_counter() - start))

        start = time.perf_counter()

        async def busy():
            while time.perf_counter() - start < duration:
                await hit()

        if rate:
            tasks = []
            for n in range(rate * duration):
                await asyncio.sleep(max(0, start + n / rate - time.perf_counter()))
                tasks.append(asyncio.create_task(hit()))
            await asyncio.gather(*tasks)
        else:
            await asyncio.gather(*(busy() for _ in range(20)))
        elapsed = time.perf_counter() - start
        p95 = sorted(samples)[math.ceil(len(samples) * 0.95) - 1]
        print(
            f"{size=} {rate=} {duration=} requests={len(samples)} elapsed={elapsed:.2f} "
            f"rps={len(samples) / elapsed:.1f} p95_ms={p95:.2f} {errors=}",
            flush=True,
        )
        if errors or (rate and p95 > (500 if rate == 10 else 300)):
            raise SystemExit(1)


if __name__ == "__main__":
    from pathlib import Path

    dsn = os.environ["DATABASE_URL"]
    if not dsn.endswith("/recipes_load"):
        raise SystemExit("need isolated recipes_load")
    for size, rate in [(1000, 10), (1000, 20), (10000, 20), (1000, 0)]:
        with psycopg.connect(dsn) as db:
            db.execute("DELETE FROM recipe WHERE title LIKE 'load-%'")
            db.execute(Path(__file__).with_name("seed.sql").read_text(), (size - 3,))
            assert db.execute("SELECT count(*) FROM recipe").fetchone() == (size,)
        asyncio.run(run(size, rate))
