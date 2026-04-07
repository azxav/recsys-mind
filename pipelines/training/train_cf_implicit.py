from __future__ import annotations

from pathlib import Path

import numpy as np
from implicit.als import AlternatingLeastSquares
from scipy.sparse import coo_matrix


def main() -> None:
    rng = np.random.default_rng(42)
    n_users, n_items, n_interactions = 300, 1000, 5000
    users = rng.integers(0, n_users, size=n_interactions)
    items = rng.integers(0, n_items, size=n_interactions)
    values = rng.random(n_interactions)

    matrix = coo_matrix((values, (users, items)), shape=(n_users, n_items)).tocsr()

    model = AlternatingLeastSquares(factors=64, regularization=0.01, iterations=10)
    model.fit(matrix)

    out = Path("data/models/als_factors.npz")
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out, user_factors=model.user_factors, item_factors=model.item_factors)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
