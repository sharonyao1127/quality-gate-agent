from src.agent_workflow import run_agent_workflow
from src.decision_audit import audit_dataset, score_decision
from src.eval_framework import EvalSample


def test_public_cases_are_audited_once():
    audit = audit_dataset()
    assert len(audit["rows"]) == 8
    assert all(not row["fallback"] for row in audit["rows"])


def test_review_can_catch_a_missed_high_risk():
    sample = EvalSample("payment", "change", [], "high", "human_review_required", True)
    result = run_agent_workflow("change", [], classifier_mode="hybrid")
    row = score_decision(sample, result, "hybrid")
    assert row["fallback"] and row["effective"] == "keyword"
    assert row["missed_high"] and row["missed_block"]
    assert not row["missed_review"] and not row["unsafe_pass"]


def test_unknown_review_is_not_a_negative_label():
    sample = EvalSample("unknown", "change", [], "low")
    row = score_decision(sample, run_agent_workflow("change", []), "keyword")
    assert row["excess_review"] is None and row["missed_review"] is None
    sample.expected_review_required = False
    assert score_decision(sample, run_agent_workflow("change", []), "keyword")["excess_review"]
