from __future__ import annotations

from typing import Any, Dict, List

import numpy as np


class RankingService:
    def __init__(self) -> None:
        self._model = None

    def rank(self, candidates: List[Dict[str, Any]], user_features: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not candidates:
            return []

        user_vec = np.asarray(user_features.get("embedding", [0.0] * 384), dtype=float)
        for c in candidates:
            item_vec = np.asarray(c.get("embedding", [0.0] * 384), dtype=float)
            dot = float(np.dot(user_vec, item_vec) / (np.linalg.norm(item_vec) + 1e-6))
            retrieval_score = float(c.get("retrieval_score", 0.0))
            trending_score = float(c.get("trending_score", 0.0))
            c["rank_score"] = 0.55 * retrieval_score + 0.35 * dot + 0.10 * trending_score
            c["rank_features"] = {
                "retrieval_score": retrieval_score,
                "user_item_dot": dot,
                "trending_score": trending_score,
            }
        return sorted(candidates, key=lambda x: x["rank_score"], reverse=True)
