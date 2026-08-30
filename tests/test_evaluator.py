from app.services.evaluator import BenchmarkEvaluator

def test_field_evaluator():
    res_exact = BenchmarkEvaluator.evaluate_field("traffic_class", "VOICE", "VOICE")
    assert res_exact.is_match is True
    assert res_exact.score == 1.0

    res_num_tol = BenchmarkEvaluator.evaluate_field("guaranteed_mbps", 100.0, 103.0, tolerance_pct=5.0)
    assert res_num_tol.is_match is True

    res_num_fail = BenchmarkEvaluator.evaluate_field("guaranteed_mbps", 100.0, 120.0, tolerance_pct=5.0)
    assert res_num_fail.is_match is False

def test_benchmark_full_dataset():
    report = BenchmarkEvaluator.evaluate_benchmark(method="hybrid")
    assert report.total_samples >= 10
    assert report.schema_compliance_rate == 1.0
    assert report.overall_f1 >= 0.90
    assert report.numeric_tolerance_f1 >= 0.90
    assert len(report.sample_evaluations) == report.total_samples
