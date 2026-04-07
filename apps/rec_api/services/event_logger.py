from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

from apps.rec_api.clients.redis_client import RedisClient


class EventLoggerService:
    def __init__(self, redis_client: RedisClient, stream_key: str) -> None:
        self.redis = redis_client
        self.stream_key = stream_key

    async def log(self, event_type: str, payload: Dict[str, Any]) -> None:
        record = {
            "event_type": event_type,
            "timestamp": payload.get("timestamp", datetime.utcnow().isoformat()),
            **payload,
        }
        await self.redis.xadd(self.stream_key, record)
