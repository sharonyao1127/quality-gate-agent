from src.payment_benchmark import benchmark, MeteredClassifier
from src.llm_risk_classifier import ClassifierUsage


def test_paired_cases_and_repeats():
    report = benchmark(repeats=2)
    assert report["fault_trials"] == report["control_trials"] == 12
    assert sum(report["outcomes"].values()) == 12
    assert len({(r["case"], r["trial"]) for r in report["rows"]}) == 24
    assert all(r["cost_usd"] is None for r in report["rows"])


def test_fallback_is_excluded(monkeypatch):
    classifier = MeteredClassifier()
    monkeypatch.setattr(classifier, "classify_with_usage", lambda *args: (
        None, ClassifierUsage(prompt_tokens=10, completion_tokens=5, total_tokens=15)))
    report = benchmark("hybrid", classifier=classifier, rates=[1, 2])
    assert report["fallback_count"] == 12 and report["fault_trials"] == 0
    assert report["rows"][0]["cost_usd"] == 20 / 1e6
