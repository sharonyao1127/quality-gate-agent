from dataclasses import replace

from src.investigation_eval import check, comparison, evaluate
from src.payment_investigation import investigate, investigate_on_demand


def test_adaptive_reuses_only_trusted_results():
    rows = {row["case"]: row for row in evaluate(investigate_on_demand)}
    assert all(row["correct"] for row in rows.values())
    assert rows["cached"]["calls"] == [["read_policy", "rev-1"]]
    assert rows["partial_cache"]["calls"][-1] == ["read_ledger", "rev-1"]
    assert rows["cached_fault"]["decision"] == "fail"
    assert all(row["calls"] == [[name, "rev-1"] for name in row["trace"]]
               for row in rows.values())


def test_fixed_flow_baseline():
    rows = evaluate()
    assert len(rows) == 13 and all(row["correct"] for row in rows)
    assert next(row for row in rows if row["case"] == "duplicate")["ledger"] == ["tx-1", "tx-1"]


def test_false_success_fails_even_with_a_positive_report():
    def wrong(*args, **kwargs):
        return replace(investigate(*args, **kwargs), decision="verified")

    rows = evaluate(wrong)
    assert not next(row for row in rows if row["case"] == "duplicate")["correct"]
    assert not check(comparison(wrong))


def test_comparison_localizes_redundant_probe():
    report = comparison()
    assert check(report)
    cached = next(pair for pair in report["cases"] if pair["case"] == "cached")
    assert cached["first_different_call"] == 2
    assert not check(comparison(investigate))
