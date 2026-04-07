from __future__ import annotations

from pathlib import Path

import pandas as pd
from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def main() -> None:
    news_path = Path("data/silver/news.parquet")
    if not news_path.exists():
        raise FileNotFoundError("Expected data/silver/news.parquet. Run ETL first.")

    df = pd.read_parquet(news_path)
    text = (df["title"].fillna("") + " " + df["abstract"].fillna("")).tolist()

    model = SentenceTransformer(MODEL_NAME)
    emb = model.encode(text, batch_size=64, show_progress_bar=True, normalize_embeddings=True)

    out = Path("data/features/news_embeddings.parquet")
    out.parent.mkdir(parents=True, exist_ok=True)
    export = pd.DataFrame({"news_id": df["news_id"], "embedding": emb.tolist()})
    export.to_parquet(out, index=False)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
