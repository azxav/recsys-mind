from pipelines.evaluation.ope_ips_dr import doubly_robust, ips


def test_ips_positive() -> None:
    val = ips([(1.0, 0.5), (0.0, 0.5)])
    assert val >= 0.0


def test_dr_runs() -> None:
    val = doubly_robust([(1.0, 0.5, 0.2), (0.0, 0.5, 0.2)])
    assert isinstance(val, float)
