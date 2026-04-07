from __future__ import annotations

from typing import Iterable, Tuple


def ips(samples: Iterable[Tuple[float, float]]) -> float:
    data = list(samples)
    if not data:
        return 0.0
    return sum(reward / propensity for reward, propensity in data if propensity > 0) / len(data)


def doubly_robust(samples: Iterable[Tuple[float, float, float]]) -> float:
    data = list(samples)
    if not data:
        return 0.0
    # tuple: reward, propensity, direct_method_estimate
    acc = 0.0
    for reward, propensity, dm in data:
        correction = (reward - dm) / propensity if propensity > 0 else 0.0
        acc += dm + correction
    return acc / len(data)
