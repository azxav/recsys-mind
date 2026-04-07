from __future__ import annotations

from typing import Any, Dict, List

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, PointStruct, VectorParams


class QdrantVectorClient:
    def __init__(self, url: str, collection: str = "news_embeddings", dim: int = 384) -> None:
        self.client = QdrantClient(url=url)
        self.collection = collection
        self.dim = dim

    def ensure_collection(self) -> None:
        collections = [c.name for c in self.client.get_collections().collections]
        if self.collection not in collections:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=self.dim, distance=Distance.COSINE),
            )

    def upsert(self, items: List[Dict[str, Any]]) -> None:
        if not items:
            return
        points = [
            PointStruct(id=item["id"], vector=item["vector"], payload=item.get("payload", {})) for item in items
        ]
        self.client.upsert(collection_name=self.collection, points=points)

    def search(self, vector: List[float], limit: int = 100) -> List[Dict[str, Any]]:
        hits = self.client.search(collection_name=self.collection, query_vector=vector, limit=limit)
        return [
            {
                "news_id": str(hit.id),
                "score": float(hit.score),
                "payload": hit.payload or {},
                "embedding": vector,
            }
            for hit in hits
        ]
