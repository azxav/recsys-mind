from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", default="data/raw/MINDsmall_train")
    parser.add_argument("--out-dir", default="data/silver")
    return parser.parse_args()


def sessionize(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["user_id", "time"]).copy()
    df["prev_time"] = df.groupby("user_id")["time"].shift(1)
    gap = (df["time"] - df["prev_time"]).dt.total_seconds().fillna(0)
    df["new_session"] = (gap > 1800).astype(int)
    df["session_ordinal"] = df.groupby("user_id")["new_session"].cumsum()
    df["session_id"] = df["user_id"] + "_" + df["session_ordinal"].astype(str)
    return df


def synthesize_device(user_id: str) -> str:
    bucket = int(hashlib.md5(user_id.encode("utf-8")).hexdigest(), 16) % 10
    if bucket < 6:
        return "mobile"
    if bucket < 9:
        return "desktop"
    return "tablet"


def compute_dwell(clicked: int, title: str, abstract: str, device: str, rng: np.random.Generator) -> float:
    if clicked == 0:
        return 0.0
    base = 2.5 + min((len(title) + len(abstract)) / 400.0, 1.5)
    if device == "mobile":
        base -= 0.2
    dwell = rng.lognormal(mean=base, sigma=0.5)
    return float(min(dwell, 300.0))


def main() -> None:
    args = parse_args()
    in_dir = Path(args.input_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    behaviors = pd.read_csv(
        in_dir / "behaviors.tsv",
        sep="\t",
        names=["impression_id", "user_id", "time", "history", "impressions"],
    )
    news = pd.read_csv(
        in_dir / "news.tsv",
        sep="\t",
        names=[
            "news_id",
            "category",
            "subcategory",
            "title",
            "abstract",
            "url",
            "title_entities",
            "abstract_entities",
        ],
    )
    behaviors["time"] = pd.to_datetime(behaviors["time"])
    behaviors = sessionize(behaviors)

    rows = []
    rng = np.random.default_rng(42)
    news_lookup = news.set_index("news_id").to_dict(orient="index")

    for rec in behaviors.itertuples(index=False):
        device = synthesize_device(rec.user_id)
        for token in str(rec.impressions).split(" "):
            news_id, label = token.rsplit("-", 1)
            meta = news_lookup.get(news_id, {})
            rows.append(
                {
                    "impression_id": rec.impression_id,
                    "user_id": rec.user_id,
                    "session_id": rec.session_id,
                    "timestamp": rec.time,
                    "news_id": news_id,
                    "clicked": int(label),
                    "device_type": device,
                    "dwell_seconds": compute_dwell(
                        int(label),
                        str(meta.get("title", "")),
                        str(meta.get("abstract", "")),
                        device,
                        rng,
                    ),
                }
            )

    interactions = pd.DataFrame(rows)
    interactions.to_parquet(out_dir / "interactions.parquet", index=False)
    news.to_parquet(out_dir / "news.parquet", index=False)
    print(f"Saved {out_dir / 'interactions.parquet'} and {out_dir / 'news.parquet'}")


if __name__ == "__main__":
    main()
