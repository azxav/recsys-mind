from apps.rec_api.services.diversity import DiversityService


def test_mmr_returns_k_items() -> None:
    service = DiversityService()
    ranked = [
        {"news_id": f"n{i}", "rank_score": 1.0 / (i + 1), "embedding": [float(i % 2)] * 384}
        for i in range(20)
    ]
    out = service.rerank_mmr(ranked, k=5, lambda_diversity=0.6)
    assert len(out) == 5
    assert out[0]["news_id"] == "n0"
