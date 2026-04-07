from pipelines.evaluation.offline_metrics import mrr, ndcg_at_k


def evaluate_impression(labels: list[int]) -> dict[str, float]:
    return {"mrr": mrr(labels), "ndcg@5": ndcg_at_k(labels, 5), "ndcg@10": ndcg_at_k(labels, 10)}
