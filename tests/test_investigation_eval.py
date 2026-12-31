from dataclasses import replace

from src.investigation_eval import evaluate
from src.payment_investigation import investigate


def test_fixed_flow_baseline():
    rows = evaluate()
    assert len(rows) >= 6 and all(row["correct"] for row in rows)
    assert next(row for row in rows if row["case"] == "duplicate")["ledger"] == ["tx-1", "tx-1"]


def test_false_success_fails_even_with_a_positive_report():
    def wrong(*args, **kwargs):
        return replace(investigate(*args, **kwargs), decision="verified")

    rows = evaluate(wrong)
    assert not next(row for row in rows if row["case"] == "duplicate")["correct"]
