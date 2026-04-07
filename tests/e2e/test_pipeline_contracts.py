from pipelines.evaluation.mind_eval_compat import evaluate_impression


def test_eval_contract() -> None:
    out = evaluate_impression([1, 0, 0, 0, 0])
    assert "mrr" in out
    assert "ndcg@10" in out
