from __future__ import annotations

from pathlib import Path

import pandas as pd


def main() -> None:
    path = Path("data/silver/interactions.parquet")
    if not path.exists():
        raise FileNotFoundError("Run etl_impressions.py first")

    df = pd.read_parquet(path)
    grouped = df.groupby("user_id").agg(
        click_rate_7d=("clicked", "mean"),
        avg_dwell_7d=("dwell_seconds", "mean"),
        active_days_28d=("timestamp", lambda s: s.dt.date.nunique()),
    )
    out = Path("data/features/user_features.parquet")
    out.parent.mkdir(parents=True, exist_ok=True)
    grouped.reset_index().to_parquet(out, index=False)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
