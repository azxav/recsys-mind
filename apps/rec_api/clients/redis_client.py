from __future__ import annotations

from typing import Any, Dict, Optional

from redis.asyncio import Redis
from redis.exceptions import RedisError


class RedisClient:
    def __init__(self, redis_url: str) -> None:
        self._client = Redis.from_url(redis_url, decode_responses=True)

    async def ping(self) -> bool:
        return bool(await self._client.ping())

    async def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        try:
            val = await self._client.get(key)
        except RedisError:
            return None
        if not val:
            return None
        import json

        return json.loads(val)

    async def set_json(self, key: str, value: Dict[str, Any], ttl_seconds: int = 3600) -> None:
        import json

        try:
            await self._client.set(key, json.dumps(value), ex=ttl_seconds)
        except RedisError:
            return

    async def xadd(self, stream: str, fields: Dict[str, Any], maxlen: int = 200000) -> str:
        normalized = {k: str(v) for k, v in fields.items()}
        try:
            return await self._client.xadd(stream, normalized, maxlen=maxlen, approximate=True)
        except RedisError:
            return "0-0"

    async def create_group(self, stream: str, group: str) -> None:
        try:
            await self._client.xgroup_create(stream, group, id="0", mkstream=True)
        except RedisError:
            # Group already exists or stream race.
            return

    @property
    def raw(self) -> Redis:
        return self._client
