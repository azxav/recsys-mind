from __future__ import annotations

from typing import Iterable


def category_coverage(categories: Iterable[str]) -> float:
    categories = list(categories)
    if not categories:
        return 0.0
    return len(set(categories)) / len(categories)
