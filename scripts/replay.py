"""Requeue one failed event after resolving the underlying failure."""

import asyncio

import aio_pika as mq

from recipes.config import get_settings
from recipes.worker import DEAD, QUEUE


async def replay():
    url = get_settings().broker_url
    if not url:
        raise SystemExit("BROKER_URL required")
    async with await mq.connect(url, timeout=3) as connection:
        channel = await connection.channel(publisher_confirms=True, on_return_raises=True)
        queue = await channel.get_queue(DEAD)
        msg = await queue.get(fail=False, timeout=3)
        if msg:
            async with msg.process(requeue=True):
                await channel.default_exchange.publish(
                    mq.Message(
                        msg.body,
                        message_id=msg.message_id,
                        delivery_mode=mq.DeliveryMode.PERSISTENT,
                    ),
                    routing_key=QUEUE,
                    timeout=3,
                )
                print("requeued", msg.message_id)
        else:
            print("empty")


if __name__ == "__main__":
    asyncio.run(replay())
