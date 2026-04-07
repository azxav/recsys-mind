from __future__ import annotations

from typing import Any, Dict

from apps.rec_api.clients.redis_client import RedisClient


class FeatureCacheService:
    def __init__(self, redis_client: RedisClient) -> None:
        self.redis = redis_client

    async def get_user_features(self, user_id: str) -> Dict[str, Any]:
        key = f"user:{user_id}:features"
        cached = await self.redis.get_json(key)
        if cached:
            return cached
        cold = {
            "click_rate_7d": 0.0,
            "avg_dwell_7d": 0.0,
            "active_days_28d": 0.0,
            "embedding": [0.0] * 384,
        }
        await self.redis.set_json(key, cold, ttl_seconds=300)
        return cold
