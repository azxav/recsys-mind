from __future__ import annotations

import hashlib
from typing import Any, Dict, List

from apps.rec_api.clients.clickhouse_client import ClickHouseClient
from apps.rec_api.clients.qdrant_client import QdrantVectorClient


class RetrievalService:
    def __init__(self, qdrant: QdrantVectorClient, clickhouse: ClickHouseClient) -> None:
        self.qdrant = qdrant
        self.clickhouse = clickhouse

    def _stable_vector(self, user_id: str, dim: int = 384) -> List[float]:
        digest = hashlib.sha256(user_id.encode("utf-8")).digest()
        vec = []
        for i in range(dim):
            vec.append(((digest[i % len(digest)] / 255.0) - 0.5) * 2.0)
        return vec

    async def candidates(self, user_id: str, k: int = 200) -> List[Dict[str, Any]]:
        query_vec = self._stable_vector(user_id)
        dense: List[Dict[str, Any]] = []
        try:
            dense = self.qdrant.search(vector=query_vec, limit=k)
        except Exception:
            dense = []

        trending = []
        try:
            trending = self.clickhouse.fetch_trending(k=k)
        except Exception:
            trending = []

        merged: Dict[str, Dict[str, Any]] = {}
        for item in dense:
            merged[item["news_id"]] = {
                "news_id": item["news_id"],
                "retrieval_score": float(item.get("score", 0.0)),
                "embedding": item.get("embedding", query_vec),
                "source": "dense",
            }

        for i, item in enumerate(trending):
            news_id = item["news_id"]
            base = merged.get(news_id, {"news_id": news_id, "embedding": query_vec})
            base["trending_score"] = float(item["clicks"]) / max(float(item["impressions"]), 1.0)
            base["retrieval_score"] = base.get("retrieval_score", 0.0) + (1.0 / (i + 1))
            base["source"] = base.get("source", "trending")
            merged[news_id] = base

        return sorted(merged.values(), key=lambda x: x.get("retrieval_score", 0.0), reverse=True)[:k]
