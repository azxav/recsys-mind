from __future__ import annotations

from typing import Any, Dict, List

import numpy as np


class DiversityService:
    def rerank_mmr(self, ranked: List[Dict[str, Any]], k: int, lambda_diversity: float = 0.6) -> List[Dict[str, Any]]:
        if not ranked:
            return []

        selected: List[Dict[str, Any]] = [ranked[0]]
        pool = ranked[1:]

        while pool and len(selected) < k:
            best_idx = 0
            best_score = float("-inf")
            for idx, item in enumerate(pool):
                relevance = float(item.get("rank_score", 0.0))
                candidate_vec = np.asarray(item.get("embedding", [0.0] * 384), dtype=float)
                redundancy = 0.0
                for sel in selected:
                    sel_vec = np.asarray(sel.get("embedding", [0.0] * 384), dtype=float)
                    sim = float(
                        np.dot(candidate_vec, sel_vec)
                        / (np.linalg.norm(candidate_vec) * np.linalg.norm(sel_vec) + 1e-9)
                    )
                    redundancy = max(redundancy, sim)
                mmr = lambda_diversity * relevance - (1.0 - lambda_diversity) * redundancy
                if mmr > best_score:
                    best_score = mmr
                    best_idx = idx
            selected.append(pool.pop(best_idx))
        return selected[:k]
