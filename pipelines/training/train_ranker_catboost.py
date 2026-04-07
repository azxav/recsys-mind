from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostRanker, Pool


def load_or_synthesize() -> pd.DataFrame:
    path = Path("data/features/ranker_train.parquet")
    if path.exists():
        return pd.read_parquet(path)

    rng = np.random.default_rng(42)
    n_impressions = 500
    rows = []
    for imp in range(n_impressions):
        for cand in range(20):
            rows.append(
                {
                    "impression_id": imp,
                    "retrieval_score": float(rng.random()),
                    "user_item_dot": float(rng.random()),
                    "trending_score": float(rng.random()),
                    "label": int(cand == rng.integers(0, 20)),
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    df = load_or_synthesize()
    features = ["retrieval_score", "user_item_dot", "trending_score"]
    pool = Pool(
        data=df[features],
        label=df["label"],
        group_id=df["impression_id"],
    )

    model = CatBoostRanker(
        loss_function="YetiRankPairwise",
        eval_metric="NDCG:top=10",
        iterations=200,
        learning_rate=0.05,
        depth=8,
        random_seed=42,
        verbose=False,
    )
    model.fit(pool)

    output = Path("data/models/catboost_ranker.cbm")
    output.parent.mkdir(parents=True, exist_ok=True)
    model.save_model(str(output))
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
