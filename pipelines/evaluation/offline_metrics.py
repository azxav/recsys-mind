from __future__ import annotations

from typing import Iterable, List


def recall_at_k(labels: List[int], k: int) -> float:
    if not labels:
        return 0.0
    top = labels[:k]
    positives = sum(labels)
    if positives == 0:
        return 0.0
    return sum(top) / positives


def mrr(labels: Iterable[int]) -> float:
    for idx, label in enumerate(labels, start=1):
        if label:
            return 1.0 / idx
    return 0.0


def ndcg_at_k(labels: List[int], k: int) -> float:
    import math

    gains = labels[:k]
    dcg = sum((2**rel - 1) / math.log2(i + 2) for i, rel in enumerate(gains))
    ideal = sorted(labels, reverse=True)[:k]
    idcg = sum((2**rel - 1) / math.log2(i + 2) for i, rel in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0
