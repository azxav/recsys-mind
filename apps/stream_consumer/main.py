from __future__ import annotations

import asyncio
import socket

from apps.rec_api.deps import get_clickhouse, get_redis, get_settings
from apps.stream_consumer.consumer import StreamToClickHouseConsumer


async def main() -> None:
    settings = get_settings()
    consumer = StreamToClickHouseConsumer(
        redis=get_redis(),
        clickhouse=get_clickhouse(),
        stream=settings.stream_key,
        group=settings.stream_group,
        consumer_name=socket.gethostname(),
    )
    await consumer.run_forever()


if __name__ == "__main__":
    asyncio.run(main())
