from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List

from apps.rec_api.clients.clickhouse_client import ClickHouseClient
from apps.rec_api.clients.redis_client import RedisClient

logger = logging.getLogger(__name__)


class StreamToClickHouseConsumer:
    def __init__(
        self,
        redis: RedisClient,
        clickhouse: ClickHouseClient,
        stream: str,
        group: str,
        consumer_name: str,
        batch_size: int = 200,
        block_ms: int = 2000,
    ) -> None:
        self.redis = redis
        self.clickhouse = clickhouse
        self.stream = stream
        self.group = group
        self.consumer_name = consumer_name
        self.batch_size = batch_size
        self.block_ms = block_ms

    async def initialize(self) -> None:
        await self.redis.create_group(self.stream, self.group)

    def _normalize(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "timestamp": payload.get("timestamp"),
            "event_type": payload.get("event_type", "unknown"),
            "request_id": payload.get("request_id", ""),
            "impression_id": payload.get("impression_id", ""),
            "user_id": payload.get("user_id", ""),
            "session_id": payload.get("session_id", ""),
            "news_id": payload.get("news_id", ""),
            "shown_news_ids": payload.get("shown_news_ids", "").split(",")
            if payload.get("shown_news_ids")
            else [],
            "policy_id": payload.get("policy_id", ""),
            "action": payload.get("action", ""),
            "propensity": float(payload.get("propensity", 1.0)),
            "dwell_seconds": float(payload.get("dwell_seconds", 0.0)),
            "device_type": payload.get("device_type", "unknown"),
            "locale": payload.get("locale", "en-US"),
        }

    async def run_forever(self) -> None:
        await self.initialize()
        while True:
            records = await self.redis.raw.xreadgroup(
                groupname=self.group,
                consumername=self.consumer_name,
                streams={self.stream: ">"},
                count=self.batch_size,
                block=self.block_ms,
            )
            if not records:
                await asyncio.sleep(0.2)
                continue

            ack_ids: List[str] = []
            rows: List[Dict[str, Any]] = []
            for _, messages in records:
                for msg_id, fields in messages:
                    rows.append(self._normalize(fields))
                    ack_ids.append(msg_id)

            if rows:
                inserted = False
                try:
                    self.clickhouse.insert_events(rows)
                    inserted = True
                except Exception:
                    inserted = False
                    logger.exception("Failed to insert batch into ClickHouse")

                # ACK only after successful persistence to avoid silent data loss.
                if inserted:
                    await self.redis.raw.xack(self.stream, self.group, *ack_ids)
