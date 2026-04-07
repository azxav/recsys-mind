from __future__ import annotations

from pathlib import Path

import pandas as pd

from apps.rec_api.deps import get_qdrant


def main() -> None:
    path = Path("data/features/news_embeddings.parquet")
    if not path.exists():
        raise FileNotFoundError("Run build_news_embeddings.py first")

    df = pd.read_parquet(path)
    qdrant = get_qdrant()
    qdrant.ensure_collection()

    batch = []
    for row in df.itertuples(index=False):
        batch.append({"id": str(row.news_id), "vector": row.embedding, "payload": {}})
        if len(batch) >= 1000:
            qdrant.upsert(batch)
            batch.clear()
    if batch:
        qdrant.upsert(batch)
    print("Export complete")


if __name__ == "__main__":
    main()
